import sys
from submission import *
if sys.argv[1]=='cache':
 f=cache_charges
 assert f([],2,3)=={}
 assert f(iter([('x','a','read',4),('x','a','write',5),('y','a','write',5),('z','b','read',0)]),2,3)=={'x':8,'y':15,'z':0}
 for args in [([],True,3),([],3,-1),([],1,1.5),([('x','id','read',2),('x','id','bad',1)],1,1),([('x','id','read',2),('x','id','write',True)],1,1),([('x','0','write',-1)],0,0)]:
  try:f(*args)
  except ValueError:pass
  else:raise AssertionError('invalid input accepted')
else:
 f=fastest_offer
 assert f([],0) is None
 assert f([('x',4,[12]*5)],3) is None
 assert f([('a',0,[90]*4),('z',5,[0]*5)],5)=='z'
 assert f([('b',4,[]),('a',4,[3]),('c',3,[])],5)=='c'
 assert f([('b',4,[]),('a',4,[3])],5)=='a'
 assert f([('b',4,[1,99,4,80,4]),('a',4,[4]*5)],4)=='a'
 n=2**65
 assert f([('a',0,[n]*5),('b',1,[n,n,n,n+1,n+1,n+1])],1)=='b'
