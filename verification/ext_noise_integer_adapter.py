"""Black-box adapter around the producer's integer S=4 multiplier-free decoder.
Imported only AFTER the verifier's own float path was written and run.
Quantisation convention is the VERIFIER's own: yq = rint(4*y) (units of 1/4).
"""
import sys, importlib
import numpy as np


def make_hook():
    sys.path.insert(0, "external_brief")
    m = importlib.import_module("reproduce_2_results")
    from ext_noise_verifier import dec_e8

    def hook(rng, xe, ye):
        yq = np.rint(4 * ye).astype(np.int64)
        x4 = np.rint(4 * xe).astype(np.int64)
        k_int = 0
        mism = 0
        tie = 0
        fl = dec_e8(yq / 4.0)  # float decoder on the SAME quantised input
        for i in range(len(yq)):
            c, _ = m.decode_e8_multiplier_free(tuple(int(v) for v in yq[i]))
            ca = np.asarray(c)
            if (ca != x4[i]).any():
                k_int += 1
            if (np.abs(ca / 4.0 - fl[i]) > 1e-9).any():
                tie += 1  # different point; suboptimal only if strictly farther
                dint = ((yq[i] / 4.0 - ca / 4.0) ** 2).sum()
                dfl = ((yq[i] / 4.0 - fl[i]) ** 2).sum()
                if dint > dfl + 1e-9:
                    mism += 1
        k_fq = int((np.abs(fl - xe) > 1e-9).any(axis=1).sum())
        return {"k_int": k_int, "k_floatq": k_fq, "mismatch_int_vs_float_on_quantised": mism, "different_point_equal_distance_ties": tie - mism}

    return hook
