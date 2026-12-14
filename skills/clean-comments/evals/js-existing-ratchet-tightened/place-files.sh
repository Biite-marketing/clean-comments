#!/usr/bin/env bash
set -eu
here="$(dirname "$0")"
cp -R "$here/files/base/." .
git init -q -b main
git -c user.name=Fixture -c user.email=fixture@example.com add -A
git -c user.name=Fixture -c user.email=fixture@example.com commit -q -m "Initial import"
if [ -d "$here/files/head" ]; then
  git checkout -q -b feature
  cp -R "$here/files/head/." .
  git -c user.name=Fixture -c user.email=fixture@example.com add -A
  git -c user.name=Fixture -c user.email=fixture@example.com commit -q -m "Add CSV export"
fi
