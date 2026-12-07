- **Security: ``system()`` is removed from ``ux_dom.dom``.** It ran
  ``subprocess.Popen(cmd, shell=True)``, so text in ``cmd`` was shell code.
  Nothing in ux-dom or the bitplorer stack called it, so it is deleted rather
  than fixed (ADR 0004: no shims before the first release). Use
  ``subprocess.run`` with an argv list.
