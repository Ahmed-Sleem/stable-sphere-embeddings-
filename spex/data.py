"""The measured table. Every number here came out of a GPU run; none of it is fitted or extrapolated.

Source of truth for the repository's result tables too: `python -m spex.cli export` rewrites
results/tables/ from this file, so the package and the repo cannot drift apart.

Columns: corpus, lever, temp_mode, lr, drift, pip, class_nn, ndcg, recall, rank, seeds, steps
  drift    mean 1 - cos(z_seed, z_frozen) over the anchor set: how far the run moved the geometry
  pip      mean pairwise disagreement between the seeds' cosine Gram matrices (0.0 = identical)
  class_nn k=10 purity on the anchor set; ndcg/recall measured on a held-out query set
"""

TEMPERATURES = (0.005, 0.05, 0.10, 0.30)

# probe H, 2026-12-19, 36 arms x 3 seeds (11/12/13), 150 steps, batch 32, agnews / emotion / 20ng
_H = [
    ("agnews", "t005", "const", 1.5e-5, 0.0139, 0.2140, 0.733, 0.787, 0.387, 148.0),
    ("agnews", "t005", "const", 3.0e-5, 0.0483, 0.3950, 0.740, 0.791, 0.395, 141.0),
    ("agnews", "t005", "const", 6.0e-5, 0.1689, 0.5555, 0.739, 0.781, 0.401, 123.0),
    ("agnews", "t050", "const", 1.5e-5, 0.0095, 0.1638, 0.715, 0.768, 0.368, 157.0),
    ("agnews", "t050", "const", 3.0e-5, 0.0324, 0.2761, 0.713, 0.761, 0.362, 159.0),
    ("agnews", "t050", "const", 6.0e-5, 0.0963, 0.4284, 0.702, 0.747, 0.347, 159.0),
    ("agnews", "t300", "const", 4.0e-6, 0.0534, 0.0536, 0.718, 0.763, 0.359, 151.0),
    ("agnews", "t300", "const", 8.0e-6, 0.0696, 0.0795, 0.714, 0.756, 0.353, 149.0),
    ("agnews", "t300", "const", 1.6e-5, 0.0886, 0.1164, 0.701, 0.741, 0.336, 150.0),
    ("agnews", "anneal", "anneal", 1.0e-5, 0.0619, 0.0787, 0.687, 0.740, 0.327, 160.0),
    ("agnews", "anneal", "anneal", 2.0e-5, 0.0812, 0.1184, 0.665, 0.713, 0.303, 165.0),
    ("agnews", "anneal", "anneal", 4.0e-5, 0.1120, 0.1700, 0.626, 0.681, 0.278, 172.0),
    ("emotion", "t005", "const", 1.5e-5, 0.0142, 0.1008, 0.412, 0.449, 0.221, 146.0),
    ("emotion", "t005", "const", 3.0e-5, 0.0572, 0.1857, 0.409, 0.445, 0.223, 143.0),
    ("emotion", "t005", "const", 6.0e-5, 0.2392, 0.3243, 0.383, 0.399, 0.213, 135.0),
    ("emotion", "t050", "const", 1.5e-5, 0.0246, 0.1046, 0.414, 0.453, 0.229, 156.0),
    ("emotion", "t050", "const", 3.0e-5, 0.0614, 0.1763, 0.413, 0.450, 0.230, 158.0),
    ("emotion", "t050", "const", 6.0e-5, 0.1732, 0.3072, 0.398, 0.432, 0.226, 161.0),
    ("emotion", "t300", "const", 4.0e-6, 0.1441, 0.0348, 0.408, 0.444, 0.234, 148.0),
    ("emotion", "t300", "const", 8.0e-6, 0.1737, 0.0505, 0.404, 0.444, 0.236, 145.0),
    ("emotion", "t300", "const", 1.6e-5, 0.2152, 0.0724, 0.394, 0.424, 0.232, 145.0),
    ("emotion", "anneal", "anneal", 1.0e-5, 0.1603, 0.0489, 0.410, 0.453, 0.237, 154.0),
    ("emotion", "anneal", "anneal", 2.0e-5, 0.1951, 0.0666, 0.406, 0.443, 0.235, 156.0),
    ("emotion", "anneal", "anneal", 4.0e-5, 0.2460, 0.0982, 0.393, 0.425, 0.227, 162.0),
    ("20ng", "t005", "const", 1.5e-5, 0.0077, 0.1858, 0.773, 0.734, 0.480, 158.0),
    ("20ng", "t005", "const", 3.0e-5, 0.0309, 0.3869, 0.767, 0.728, 0.476, 154.0),
    ("20ng", "t005", "const", 6.0e-5, 0.1362, 0.9992, 0.741, 0.702, 0.449, 143.0),
    ("20ng", "t050", "const", 1.5e-5, 0.0088, 0.1937, 0.763, 0.723, 0.466, 163.0),
    ("20ng", "t050", "const", 3.0e-5, 0.0312, 0.3556, 0.744, 0.704, 0.449, 164.0),
    ("20ng", "t050", "const", 6.0e-5, 0.0964, 0.6067, 0.700, 0.658, 0.414, 162.0),
    ("20ng", "t300", "const", 4.0e-6, 0.0459, 0.0517, 0.763, 0.731, 0.468, 161.0),
    ("20ng", "t300", "const", 8.0e-6, 0.0748, 0.0818, 0.744, 0.721, 0.456, 158.0),
    ("20ng", "t300", "const", 1.6e-5, 0.1178, 0.1368, 0.707, 0.698, 0.422, 159.0),
    ("20ng", "anneal", "anneal", 1.0e-5, 0.0610, 0.0873, 0.731, 0.702, 0.430, 171.0),
    ("20ng", "anneal", "anneal", 2.0e-5, 0.0993, 0.1183, 0.688, 0.673, 0.389, 176.0),
    ("20ng", "anneal", "anneal", 4.0e-5, 0.1531, 0.1840, 0.625, 0.621, 0.345, 183.0),
]
# probe I, 2026-12-19, agnews, 12 arms x 3 seeds: below-0.005 temperatures. The frontier's LEFT EDGE:
# at matched drift these are worse than T=0.005 by ~19 %, so nothing sharper than 0.005 is worth running.
_I = [
    ("agnews", "t00085", "const", 2.0e-5, 0.0280, 0.3435, 0.740, 0.795, 0.396, 143.0),
    ("agnews", "t00085", "const", 5.0e-5, 0.1453, 0.6576, 0.743, 0.785, 0.407, 123.0),
    ("agnews", "t0034", "const", 2.0e-5, 0.0250, 0.2895, 0.738, 0.790, 0.391, 145.0),
    ("agnews", "t0034", "const", 5.0e-5, 0.1276, 0.5481, 0.741, 0.784, 0.402, 128.0),
    ("agnews", "t017", "const", 2.0e-5, 0.0183, 0.2495, 0.731, 0.782, 0.382, 150.0),
    ("agnews", "t017", "const", 5.0e-5, 0.0974, 0.4764, 0.741, 0.783, 0.395, 135.0),
]

# probe J, 2026-12-19, yelp_review_full (5-way stars, reviews truncated to 64 tokens), 12 fixed-temperature arms
# x 3 seeds. This corpus has NO quality headroom (trained class-NN spread 0.017) but it replicates the spread
# result harder than any other: at matched drift the soft temperature is 86-93 % below the default.
# It also breaks the older headline -- see docs/RESULTS.md. Soft arms here move FURTHER and disagree LESS.
_J = [
    ("yelp", "t005", "const", 1.5e-5, 0.0151, 0.1093, 0.266, 0.278, 0.204, 124.0),
    ("yelp", "t005", "const", 3.0e-5, 0.0555, 0.1996, 0.268, 0.278, 0.204, 119.0),
    ("yelp", "t005", "const", 6.0e-5, 0.1855, 0.3545, 0.258, 0.267, 0.201, 109.0),
    ("yelp", "t050", "const", 1.5e-5, 0.0507, 0.0991, 0.270, 0.289, 0.205, 140.0),
    ("yelp", "t050", "const", 3.0e-5, 0.1036, 0.1780, 0.272, 0.286, 0.204, 142.0),
    ("yelp", "t050", "const", 6.0e-5, 0.2261, 0.2635, 0.266, 0.273, 0.200, 144.0),
    ("yelp", "t300", "const", 4.0e-6, 0.1829, 0.0257, 0.266, 0.279, 0.202, 147.0),
    ("yelp", "t300", "const", 8.0e-6, 0.2121, 0.0384, 0.269, 0.280, 0.204, 147.0),
    ("yelp", "t300", "const", 1.6e-5, 0.2581, 0.0514, 0.270, 0.285, 0.204, 149.0),
    ("yelp", "anneal", "anneal", 1.0e-5, 0.2040, 0.0355, 0.270, 0.278, 0.202, 155.0),
    ("yelp", "anneal", "anneal", 2.0e-5, 0.2468, 0.0557, 0.268, 0.282, 0.202, 160.0),
    ("yelp", "anneal", "anneal", 4.0e-5, 0.3102, 0.0781, 0.256, 0.279, 0.197, 164.0),
]

# probe L, 2026-12-19, bbc-news (5 news categories, 980 train / 196 anchor / 49 query -- the corpus has only
# 1225 rows, so the split was scaled). NOTE: drift was NOT matched across all five temperatures; the realised
# values are carried in the rows so nothing is compared that should not be. The three at 0.077-0.080 are matched.
_L = [
    ("bbc", "t005", "const", 1.71e-5, 0.04092, 0.27509, 0.78452, 0.78903, 0.84874, 88.1),
    ("bbc", "t050", "const", 2.84e-5, 0.06380, 0.38177, 0.72024, 0.72959, 0.80839, 99.2),
    ("bbc", "t200", "const", 1.14e-5, 0.07698, 0.07288, 0.66939, 0.63255, 0.74117, 107.5),
    ("bbc", "t288", "const", 1.23e-5, 0.07704, 0.07785, 0.71361, 0.69618, 0.78176, 101.6),
    ("bbc", "t800", "const", 8.72e-6, 0.08044, 0.07533, 0.81037, 0.80281, 0.87558, 85.3),
]

#: the frozen encoder's class-NN where it was measured. Measured on yelp only; the other corpora report
#: trained-arm spread instead, because a baseline nobody printed is not a baseline.
FROZEN_CLASS_NN = {"yelp": 0.261, "bbc": 0.758}

ARMS = tuple(
    dict(corpus=c, lever=lev, temp_mode=mode, lr=lr, drift=dr, pip=pip, class_nn=cnn,
         ndcg=ndcg, recall=rec, rank=rk, seeds=3, steps=150)
    for (c, lev, mode, lr, dr, pip, cnn, ndcg, rec, rk) in (_H + _I + _J + _L)
)
CORPORA = tuple(dict.fromkeys(a["corpus"] for a in ARMS))
