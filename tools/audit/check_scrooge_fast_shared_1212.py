"""Run the frozen shared regression against the final Scrooge core."""
from unittest.mock import patch
import compose_scrooge_fast_1212 as Final
import check_scrooge_shared_1212 as Q


if __name__=='__main__':
    with patch.multiple(Q,C=Final,OUT=Final.ROOT/'build/scrooge-fast-shared-1212/receipt.json'):
        Q.main()
