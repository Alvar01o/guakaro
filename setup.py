# -*- coding: utf-8 -*-

import setuptools

setuptools.setup(
    use_scm_version={
        "write_to": "guake/_version.py",
        "local_scheme": "no-local-version",
        # Only the tags of the releases (v0.5.0) give the version. The ones of the Linux packages
        # (linux-v0.6.0) must not change it.
        "git_describe_command": "git describe --dirty --tags --long --match v[0-9]*",
    }
)
