import sys, os
print("START", sys.argv, sys.executable, os.environ.get("DJANGO_SETTINGS_MODULE"), flush=True)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
from django.core.management import execute_from_command_line
print("BEFORE", flush=True)
execute_from_command_line(sys.argv)
print("AFTER", flush=True)
