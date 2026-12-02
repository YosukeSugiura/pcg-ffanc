Source: https://github.com/mreineck/pocketfft, `master` commit
`81d171a6d5562e3aaa2c73489b70f564c633ff81`. `pocketfft.c`, `pocketfft.h`,
and `LICENSE.md` are the unmodified upstream C implementation and license.
The PC-only diagnostic backend allocates during transforms. NumPy 2.5.3 uses
the newer C++ implementation; numerical identity is not assumed.
