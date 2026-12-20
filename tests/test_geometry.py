import unittest
from app import observe

class GeometryTests(unittest.TestCase):
    zone = (.4, .4, .6, .8)
    def test_approach_and_pedestrian(self):
        p={"box":[.45,.45,.55,.65],"label":"person","id":1}
        m={"box":[.22,.45,.32,.65],"label":"motorcycle","id":2}
        _,_,history=observe([p,m],{},self.zone,0)
        m["box"]=[.31,.45,.41,.65]
        occupied,approaching,_=observe([p,m],history,self.zone,100)
        self.assertTrue(occupied)
        self.assertTrue(approaching)
    def test_receding_bike_and_bystander(self):
        old={2:((.36,.65),.04,0)}
        p={"box":[.15,.45,.25,.65],"label":"person","id":1}
        m={"box":[.23,.45,.33,.65],"label":"motorcycle","id":2}
        occupied,approaching,_=observe([p,m],old,self.zone,100)
        self.assertFalse(occupied)
        self.assertFalse(approaching)

if __name__=="__main__":
    unittest.main()
