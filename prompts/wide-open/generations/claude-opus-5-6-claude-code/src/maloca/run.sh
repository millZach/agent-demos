#!/bin/bash
tools/b light maloca/shots.py | grep -E "points|SAVED|PICT|Error|File|line"
