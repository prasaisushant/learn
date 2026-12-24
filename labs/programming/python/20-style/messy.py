"""Find servers with little free space."""
import sys, os
from pathlib import Path
from typing import Dict
class diskError( Exception ):
    """The free space of a server cannot be read."""

def load(path) :
    """Return a dictionary from server to free gigabytes."""
    free = { }
    f = open( path,encoding = 'utf-8' )
    for l in f.read( ).splitlines( ):
        name,value = l.split( ';' )
        try: free[name] = int( value )
        except ValueError:
            raise diskError( f'{name}: {value!r} is not a number' )
    count=len( free )
    return free

def low(free,limit,found = [ ]):
    """Add the names of servers below the limit to found, and return it."""
    for name,value in free.items( ):
        if value<limit and not name in found: found.append( name )
    return found

if __name__=='__main__':
    print( low( { 'beans':5,'web1':80 },10 ) )
    print( low( { 'db1':3,'web2':90 },10 ) )
