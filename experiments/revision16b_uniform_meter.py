"""Opt-in, output-preserving operation ledger for the frozen EPCG implementation.

An AST copy evaluates each arithmetic operation exactly once with Python's original
operator (including in-place operators). Only the copy is installed inside a context;
the default solver and its legacy counter are untouched. No array subclasses or
replacement numeric kernels are used. Integer/control arithmetic is excluded.
"""
import ast
import contextlib
import copy
import inspect
import operator
import textwrap
from collections import defaultdict
import numpy as np
import ffanc_norm.epcg as E

OPS = {k: getattr(operator, v) for k,v in {'Add':'add','Sub':'sub','Mult':'mul',
    'Div':'truediv','FloorDiv':'floordiv','Pow':'pow','Mod':'mod','MatMult':'matmul'}.items()}
IOPS = {k:getattr(operator,'i'+v.__name__) for k,v in OPS.items()}


def floating(x):
    return isinstance(x,(float,complex,np.floating,np.complexfloating)) or isinstance(x,np.ndarray) and x.dtype.kind in 'fc'


def size(x):
    return int(np.size(x))


def arithmetic(op,a,b,result):
    if not (floating(a) or floating(b)):return 0
    if op == 'MatMult':
        aa,bb=np.shape(a),np.shape(b)
        k=aa[-1];n=size(result)
        return n*((8*k-2) if np.iscomplexobj(a) or np.iscomplexobj(b) else (2*k-1))
    n=size(result);ca,cb=np.iscomplexobj(a),np.iscomplexobj(b)
    if op in ('Add','Sub'):return n*(2 if ca or cb else 1)
    if op=='Mult':return n*(6 if ca and cb else 2 if ca or cb else 1)
    if op=='Pow' and np.isscalar(b) and b==2:return n*(6 if ca else 1)
    return 0


class Transform(ast.NodeTransformer):
    def visit_BinOp(self,node):
        if (isinstance(node.op,ast.Pow) and isinstance(node.right,ast.Constant) and node.right.value==2
                and isinstance(node.left,ast.Call) and ast.unparse(node.left.func) in ('np.abs','np.absolute')
                and len(node.left.args)==1 and not node.left.keywords):
            return ast.copy_location(ast.Call(ast.Name('_um_magsq',ast.Load()),[self.visit(node.left.args[0])],[]),node)
        self.generic_visit(node);name=type(node.op).__name__
        if name not in OPS:return node
        return ast.copy_location(ast.Call(ast.Name('_um_bin',ast.Load()),[ast.Constant(name),node.left,node.right],[]),node)

    def visit_AugAssign(self,node):
        if 'direct_flops' in ast.unparse(node.target):return node
        target=copy.deepcopy(node.target)
        for n in ast.walk(target):
            if hasattr(n,'ctx'):n.ctx=ast.Load()
        value=self.visit(node.value);name=type(node.op).__name__
        if name not in IOPS:return node
        return ast.copy_location(ast.Assign([node.target],ast.Call(ast.Name('_um_aug',ast.Load()),[ast.Constant(name),target,value],[])),node)

    def visit_Call(self,node):
        self.generic_visit(node)
        return ast.copy_location(ast.Call(ast.Name('_um_call',ast.Load()),[node.func,*node.args],node.keywords),node)


class UniformMeter:
    def __init__(self):
        self.rows=[];self.phase='solver';self.count=defaultdict(float);self.saved={}

    def magsq(self,a):
        # Evaluate the frozen abs-then-square expression unchanged. Its declared
        # logical magnitude-square kernel is two real squares and one add.
        result=np.abs(a)**2
        self.count[self.phase]+=size(result)*(3 if np.iscomplexobj(a) else 1)
        return result

    def bin(self,op,a,b):
        r=OPS[op](a,b);self.count[self.phase]+=arithmetic(op,a,b,r);return r

    def aug(self,op,a,b):
        r=IOPS[op](a,b);self.count[self.phase]+=arithmetic(op,a,b,r);return r

    def call(self,fn,*args,**kw):
        r=fn(*args,**kw)
        name=getattr(fn,'__name__','');module=getattr(fn,'__module__','') or ''
        bound=getattr(fn,'__self__',None)
        numpy=module.startswith('numpy') or isinstance(bound,np.ndarray)
        cost=0
        if name in ('rfft','irfft') and (numpy or isinstance(bound,E.FFTCounter)):
            n=kw.get('n',args[1] if len(args)>1 else None)
            axis=kw.get('axis',-1)
            if n is None:n=np.shape(args[0])[axis] if name=='rfft' else 2*(np.shape(args[0])[axis]-1)
            batches=size(args[0])//np.shape(args[0])[axis]
            cost=batches*E.fft_flops(n)
        elif numpy:
            a=bound if isinstance(bound,np.ndarray) else (args[0] if args else None)
            if name in ('dot','vdot','inner','outer','multiply','add','subtract','square'):
                if name=='square':cost=size(r)*(6 if np.iscomplexobj(a) else 1)
                elif name=='outer':cost=size(r)*(6 if np.iscomplexobj(a) and np.iscomplexobj(args[1]) else 1)
                elif name in ('multiply','add','subtract'):cost=arithmetic({'multiply':'Mult','add':'Add','subtract':'Sub'}[name],args[0],args[1],r)
                elif name in ('dot','vdot','inner'):
                    b=args[0] if isinstance(bound,np.ndarray) else args[1]
                    k=np.shape(a)[-1];cost=size(r)*((8*k-2) if np.iscomplexobj(a) or np.iscomplexobj(b) else (2*k-1))
            elif name in ('sum','mean','cumsum'):
                cost=max(0,size(a)-(1 if name=='cumsum' else size(r)))*(2 if np.iscomplexobj(a) else 1)
            elif name in ('absolute','abs') and np.iscomplexobj(a):cost=3*size(r) # two squares + addition; sqrt excluded
            elif name=='conj' or name=='conjugate':cost=0 # sign change
            elif name=='trace':cost=max(0,min(np.shape(a)[-2:])-1)
            elif name=='solve':raise RuntimeError('uniform meter: dense solve is outside the frozen PCG profile')
            elif name=='norm':cost=2*size(a)-1 # square sum; sqrt excluded
        self.count[self.phase]+=cost
        return r

    @contextlib.contextmanager
    def scope(self,phase):
        previous=self.phase;self.phase=phase
        try:yield
        finally:self.phase=previous

    def mark(self,phase):self.phase=phase

    def compile(self,fn):
        source=textwrap.dedent(inspect.getsource(fn));tree=ast.parse(source)
        if fn.__name__=='_update_core':
            body=tree.body[0].body;new=[]
            for stmt in body:
                s=ast.unparse(stmt)
                phase=('window' if s.startswith('sg = self._segment_stats') else
                       'stage1' if s.startswith('if c.detect and c.screen_fa') else
                       'stage2' if s.startswith('if run_score:') else None)
                if phase:new.append(ast.Expr(ast.Call(ast.Name('_um_mark',ast.Load()),[ast.Constant(phase)],[])))
                if s.startswith('if self.ev is not None:'):
                    stmt=ast.With([ast.withitem(ast.Call(ast.Name('_um_scope',ast.Load()),[ast.Constant('event')],[]))],[stmt])
                new.append(stmt)
            tree.body[0].body=new
        tree=Transform().visit(tree);ast.fix_missing_locations(tree)
        namespace=dict(fn.__globals__,_um_bin=self.bin,_um_aug=self.aug,_um_call=self.call,_um_mark=self.mark,_um_scope=self.scope,_um_magsq=self.magsq)
        exec(compile(tree,fn.__code__.co_filename,'exec'),namespace)
        return namespace[fn.__name__]

    def __enter__(self):
        meter=self
        for name,fn in vars(E.EPCG).items():
            if inspect.isfunction(fn) and fn.__code__.co_filename == E.__file__:self.saved[name]=fn
        compiled_methods={name:self.compile(fn) for name,fn in self.saved.items()}
        for name,compiled in compiled_methods.items():
            if name in ('_finish_hop','_start_event','_localize'):
                phase={'_finish_hop':'solver','_start_event':'event','_localize':'localization'}[name]
                def scoped(obj,*args,_fn=compiled,_phase=phase,**kw):
                    with meter.scope(_phase):return _fn(obj,*args,**kw)
                setattr(E.EPCG,name,scoped)
            elif name=='__post_init__':
                def initialize(obj,*args,_fn=compiled,**kw):
                    with meter.scope('startup'):
                        result=_fn(obj,*args,**kw)
                    meter.startup=dict(meter.count);return result
                setattr(E.EPCG,name,initialize)
            elif name=='update':
                def update(obj,*args,_fn=compiled,**kw):
                    meter.count=defaultdict(float, getattr(meter,'startup',{}));meter.startup={};meter.phase='solver'
                    result=_fn(obj,*args,**kw)
                    row=dict(meter.count);row['stop']=obj.stop
                    row['total']=sum(meter.count.values());row['detector']=sum(meter.count[k] for k in ('window','stage1','stage2','localization'))
                    meter.rows.append(row);return result
                setattr(E.EPCG,name,update)
            else:setattr(E.EPCG,name,compiled)
        return self

    def __exit__(self,*exc):
        for name,fn in self.saved.items():setattr(E.EPCG,name,fn)
