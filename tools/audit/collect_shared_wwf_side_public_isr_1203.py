"""Only the five public contexts; single writer of the existing ISR receipt."""
import argparse
import ctypes

import collect_shared_wwf_side_isr_1203 as Base
import check_shared_wwf_side_public_isr_1203 as Public


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names',nargs='+',choices=Public.NAMES,default=Public.NAMES)
    args=parser.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=Base.F.T.ROM.read_bytes();data=Base.load(raw)
    for name in args.names:
        assert name not in data['cohorts'],('Completed public context',name)
        value=Public.qualify(raw,names=(name,))
        assert value['passed']and not value['limited_smoke']
        value['bindings']=Base.bindings()
        data['cohorts'][name]=value
        Base.save(data)


if __name__=='__main__':main()
