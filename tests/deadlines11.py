# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the actual frame controller on the host, with no game files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
RT = Path(__file__).resolve().parents[1] / "bloodborne-next/runtime"
path = RT / "gpu/shim/bbport_frame_rate.cpp"
data = path.read_text()
start = data.index("struct MiniDeadlines {")
end = data.index("static u64 PS4_SYSV_ABI MiniNextDeadline", start)
source = """
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
using u64=uint64_t;
""" + data[start:end] + """
int main() {
    for (unsigned n : {0,1600,3300,5200}) {
        std::mt19937 rng(21);
        MiniDeadlines t;
        assert(t.Target(20,10,33333,n)==33333);
        assert(t.Target(100000,200000,33333,n)==33333);
        assert(t.Target(10000,20000,16667,n)==16667);
        assert(t.Target(10000,20000,11111,n)==11111);
        assert(t.Target(10000,20000,33333,n)==33333);
        u64 start=100000000;
        u64 stamp=start;
        for (unsigned j=1;j<=500000;++j) {
            unsigned busy=j<1000?22000:rng()%15<4?33000+rng()%13500:20000+rng()%13333;
            u64 wait=t.Target(stamp,stamp+busy,33333,n);
            assert(33333-n<=wait && wait<=33333);
            assert(t.debt3<=n*3);
            stamp+=std::max<u64>(busy,wait);
            assert(stamp-start>=u64(j)*33333);
        }
        assert(t.Target(stamp,stamp+50100,33333,n)==33333 && t.debt3==0);
    }
    MiniDeadlines t;
    assert(t.Target(10000,20000,33333,5200)==33333);
    assert(t.Target(50000,70000,33333,5200)==28134);
    assert(t.Target(78134,98134,33333,5200)==33333);
    assert(t.Target(111467,131467,33333,5200)==33333);
    assert(t.Target(200000,220000,33333,5200)==33333);
    assert(t.Target(240000,252000,33333,5200)==28134);
    assert(t.Target(280000,292000,33333,6200)==33333 && !t.debt3);
    puts("2,000,000 intervals, recovery bound, pause and clock reset verified.");
}
"""
with TemporaryDirectory() as t:
    c = Path(t) / "test.cpp"
    c.write_text(source)
    subprocess.run(["xcrun","clang++","-fsanitize=address,undefined","-std=c++20",
                   "-O1",c,"-o",c.with_suffix("")],check=True)
    subprocess.run([c.with_suffix("")],check=True)
