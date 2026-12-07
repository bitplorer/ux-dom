- **Security: ``system()`` takes an argv list and never runs a shell.** It ran
  ``subprocess.Popen(cmd, shell=True)``, so text in ``cmd`` was shell code. A
  string now raises ``TypeError``; arguments reach the program verbatim.
