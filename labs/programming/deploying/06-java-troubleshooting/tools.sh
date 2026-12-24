#!/bin/bash
# Runs a tool of the JDK against process 1 of a container that has only a JRE.
# Example: ./tools.sh trouble jcmd 1 Thread.print
target=$1; shift
docker run --rm --pid "container:$target" --cap-add SYS_PTRACE eclipse-temurin:25-jdk "$@"
