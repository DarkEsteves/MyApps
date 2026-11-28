"""Compila testpyd.pyx para testpyd.pyd (extensao Cython).

Uso:
    G:\\Python\\python.exe setup.py build_ext --inplace
"""
from setuptools import setup, Extension
from Cython.Build import cythonize
from pathlib import Path

# Pasta do plugin (onde vive o .pyx)
HERE = Path(__file__).resolve().parent

extensions = [
    Extension(
        "api",                      # nome do modulo resultado (api.pyd)
        # TEM de ser "api": o loader carrega-o como api.pyd e procura PyInit_api
        sources=[str(HERE / "testpyd.pyx")],
        include_dirs=[],            # nenhum include extra
        define_macros=[],           # sem macros especiais
        extra_compile_args=[],      # compilador default do Python 3.14 (MSVC)
        extra_link_args=[],
    ),
]

setup(
    name="testpyd",
    version="0.1.0",
    ext_modules=cythonize(
        extensions,
        compiler_directives={
            "language_level": "3",  # Python 3
            "boundscheck": False,   # mais rapido
            "wraparound": False,    # mais rapido
        },
    ),
)
