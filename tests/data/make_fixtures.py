"""Make the small VIRCAM test files in tests/data from CASU originals.

The files keep the real primary and detector headers of a stacked pawprint
and its confidence map, but replace each 2k x 2k image with a small array, so
they are a few hundred kB. Usage:

    python tests/data/make_fixtures.py /path/to/v20121122_00088_st.fit

The confidence map is looked for next to the image (``*_st_conf.fit``).
"""
import os
import sys

import numpy as np
from astropy.io import fits

SIZE = 64
HERE = os.path.dirname(os.path.abspath(__file__))


def shrink(src, dst, value, dtype):
    with fits.open(src) as hdul:
        out = [fits.PrimaryHDU(header=hdul[0].header)]
        for hdu in hdul[1:]:
            header = hdu.header.copy()
            for key in ("CHECKSUM", "DATASUM"):
                header.remove(key, ignore_missing=True)
            data = np.full((SIZE, SIZE), value, dtype=dtype)
            out.append(fits.CompImageHDU(data=data, header=header, compression_type="RICE_1"))
        # Some CASU cards are not quite FITS standard; let astropy repair them
        fits.HDUList(out).writeto(dst, overwrite=True, output_verify="silentfix")
    print(f"wrote {dst} ({os.path.getsize(dst) / 1e3:.0f} kB)")


if __name__ == "__main__":
    raw = sys.argv[1]
    name = os.path.basename(raw).replace(".fit", "_small.fit")
    shrink(raw, os.path.join(HERE, name), 0.0, np.float32)
    shrink(raw.replace("_st.fit", "_st_conf.fit"), os.path.join(HERE, name.replace("_st_small", "_st_conf_small")),
           100, np.int16)
