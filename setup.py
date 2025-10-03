#!/usr/bin/env python

import os
from setuptools import setup
import subprocess

# convert readme to rst format
try:
   with open('README.md') as f:
       long_description = f.read()
except:
   long_description = ''

versionfile = "PodSixNet/version.py"
if not os.path.isfile(versionfile):
    # assume git checkout
    __version__ = str(subprocess.check_output(["git", "describe", "--tag", "--always"])).strip("\n")
else:
    # created by pip
    exec(open(versionfile).read())

setup(
    version=__version__,
    name='PodSixNet',
    description='Multiplayer networking library for games',
    long_description=long_description,
    long_description_content_type="text/markdown",
    author='Chris McCormick',
    author_email='chris@mccormick.cx',
    url='https://github.com/chr15m/PodSixNet',
    packages=['PodSixNet'],
)