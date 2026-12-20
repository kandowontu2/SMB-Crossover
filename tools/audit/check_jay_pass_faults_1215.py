"""Check write and verify faults using the actual mounted instruction as phase."""
import check_jay_countdown_faults_1215 as faults
import study_jay_pass_1215 as build


class CPU(faults.CPU):
    compare_pc = 0xba63

    def phase(self, m):
        return (0x91, 0xd1).index(m.ram[1][0x1a61])


if __name__ == '__main__':
    raw = faults.T.ROM.read_bytes()
    image = build.compose(raw)
    assert build.inverse(image) == raw
    assert len(faults.exercise(image, ('JAY MCCRAY', 'STEVE HERMANN'), CPU)) == 16
