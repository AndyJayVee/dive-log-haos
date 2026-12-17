#!/bin/sh
set -eu
chgrp diver /data
chmod g+x /data
install -d -o diver -g diver -m 700 /data/dive-log
export HOME=/home/diver
exec setpriv --reuid=diver --regid=diver --init-groups python server.py
