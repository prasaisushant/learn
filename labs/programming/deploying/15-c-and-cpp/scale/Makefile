CC       = gcc
CFLAGS  ?= -O2 -g -Wall -Wextra

all: scale

# The program needs the library. -L. means "search here", -lweigh means libweigh.so.
scale: main.o libweigh.so
	$(CC) -o $@ main.o -L. -lweigh $(LDFLAGS)

libweigh.so: weigh.o
	$(CC) -shared -o $@ weigh.o

%.o: %.c weigh.h
	$(CC) $(CFLAGS) -fPIC -c -o $@ $<

# Everything in one file, also the C library.
scale-static: main.o weigh.o
	$(CC) -static -o $@ main.o weigh.o

install: scale
	install -D scale $(DESTDIR)/usr/local/bin/scale
	install -D libweigh.so $(DESTDIR)/usr/local/lib/libweigh.so

clean:
	rm -f *.o *.so scale scale-static label core

.PHONY: all install clean
