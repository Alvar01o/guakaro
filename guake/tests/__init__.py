import builtins

from guake.macos import IS_MACOS

if IS_MACOS:
    from guake.macos.i18n import gettext
else:
    from locale import gettext

builtins.__dict__["_"] = gettext
