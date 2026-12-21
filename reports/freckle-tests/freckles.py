"""Independent freckle measurement for testing the report's claims.

Pipeline: MediaPipe face landmarks -> metric scale from the iris -> skin mask
and face regions in a face-aligned frame -> per-pixel surface-area factor from
the landmark depths -> black top-hat detection in CIELAB L* -> per-freckle size,
darkness, evenness and colour.

All lengths are in mm on the skin surface unless stated. Darkness is reported
two ways: relative to the local median skin lightness in L*, and as the
fraction of light lost in linear luminance Y (1 - Y/Y_skin).
"""

import json
import math
import os

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.vision import FaceLandmarksConnections as C
from scipy import ndimage as ndi
from scipy import stats
from skimage import color as skcolor

MODEL = os.path.join(os.path.dirname(__file__), "..", "models", "face_landmarker.task")
IRIS_MM = 11.7  # horizontal visible iris diameter, adult mean
CLOSE_MM = 6.5  # disc used for the skin estimate (as in the report)
MIN_D_MM, MAX_D_MM = 0.3, 6.0
MAX_ELONG = 3.0
MIN_PX = 2.5  # minimum blob diameter in pixels: below this, spots, pores and grain look alike
ABS_T = 0.04  # minimum relative darkness below the closing, in L*
LOCAL = False  # threshold from the local texture rather than one value per face
LOCAL_K = 3.0
REF = os.environ.get("FRECKLE_REF", "close")  # "close": the original method; "median": modified

REGIONS = [
    "forehead", "temple", "under_eye", "inner_cheek", "outer_cheek",
    "upper_lip", "chin", "jaw", "nose_bridge", "nose_side", "nose_tip", "nose_wing",
]

# Landmark sets (MediaPipe 478-point topology).
NOSE_TIP = 4
SUBNASALE = 2
NOSE_ROOT = 168
R_EYE_OUT, L_EYE_OUT = 33, 263
R_EYE_LOW, L_EYE_LOW = 145, 374
MOUTH_TOP, MOUTH_BOTTOM = 0, 17
MOUTH_R, MOUTH_L = 61, 291
BROW_TOP = [105, 334, 66, 296]
NOSE_OUTLINE = [168, 193, 245, 188, 174, 236, 198, 209, 49, 129, 64, 98, 97, 2, 326, 327,
                294, 358, 279, 429, 420, 456, 399, 412, 465, 417]


def _poly(conns):
    """Ordered polygon from a set of contour connections."""
    nxt = {}
    for c in conns:
        nxt.setdefault(c.start, c.end)
    start = conns[0].start
    order, cur = [start], nxt[start]
    while cur != start and cur in nxt and len(order) < 200:
        order.append(cur)
        cur = nxt[cur]
    return order


def _triangles():
    edges = {(min(c.start, c.end), max(c.start, c.end)) for c in C.FACE_LANDMARKS_TESSELATION}
    nb = {}
    for a, b in edges:
        nb.setdefault(a, set()).add(b)
        nb.setdefault(b, set()).add(a)
    tris = set()
    for a, b in edges:
        for c in nb[a] & nb[b]:
            tris.add(tuple(sorted((a, b, c))))
    return np.array(sorted(tris))


TRIS = _triangles()
_landmarker = None


def landmarker():
    global _landmarker
    if _landmarker is None:
        opts = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=MODEL), num_faces=2,
            output_facial_transformation_matrixes=True)
        _landmarker = vision.FaceLandmarker.create_from_options(opts)
    return _landmarker


def detect_landmarks(rgb):
    """Return (478, 3) landmarks in pixels (z in the same pixel units) or None."""
    h, w = rgb.shape[:2]
    res = landmarker().detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    if not res.face_landmarks:
        return None, 0
    lm = res.face_landmarks[0]
    pts = np.array([[p.x * w, p.y * h, p.z * w] for p in lm])
    return pts, len(res.face_landmarks)


def face_geometry(pts):
    """Scale (px per mm), face frame and yaw estimate from landmarks."""
    def iris_d(idx):
        ring = pts[idx, :2]
        return 0.5 * (np.linalg.norm(ring[0] - ring[2]) + np.linalg.norm(ring[1] - ring[3]))
    d_r = iris_d([469, 470, 471, 472])
    d_l = iris_d([474, 475, 476, 477])
    px_per_mm = max(d_r, d_l) / IRIS_MM  # the nearer eye is less foreshortened
    ex = pts[L_EYE_OUT, :2] - pts[R_EYE_OUT, :2]
    ex = ex / np.linalg.norm(ex)
    ey = np.array([ex[1], -ex[0]])  # image up, roughly
    if np.dot(ey, pts[NOSE_ROOT, :2] - pts[SUBNASALE, :2]) < 0:
        ey = -ey
    # Yaw from the depth difference of the eye corners.
    dz = pts[L_EYE_OUT, 2] - pts[R_EYE_OUT, 2]
    dx = np.linalg.norm(pts[L_EYE_OUT, :2] - pts[R_EYE_OUT, :2])
    yaw = math.degrees(math.atan2(dz, dx))
    face_w = np.linalg.norm(pts[234, :2] - pts[454, :2])
    return dict(px_per_mm=px_per_mm, ex=ex, ey=ey, yaw=yaw, face_w_px=face_w,
                iris_r=d_r, iris_l=d_l)


def _fill(shape, poly_pts, value=1):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.round(poly_pts).astype(np.int32)], value)
    return m.astype(bool)


def masks_and_regions(shape, pts, geo, lab=None):
    h, w = shape
    ppm = geo["px_per_mm"]
    face = _fill((h, w), pts[_poly(C.FACE_LANDMARKS_FACE_OVAL), :2])
    face = ndi.binary_erosion(face, iterations=max(1, int(4 * ppm)))
    excl = np.zeros((h, w), bool)
    for conns, grow in ((C.FACE_LANDMARKS_LEFT_EYE, 4), (C.FACE_LANDMARKS_RIGHT_EYE, 4),
                        (C.FACE_LANDMARKS_LEFT_EYEBROW, 3), (C.FACE_LANDMARKS_RIGHT_EYEBROW, 3),
                        (C.FACE_LANDMARKS_LIPS, 3)):
        idx = sorted({c.start for c in conns} | {c.end for c in conns})
        hull = cv2.convexHull(np.round(pts[idx, :2]).astype(np.int32))
        m = np.zeros((h, w), np.uint8)
        cv2.fillConvexPoly(m, hull, 1)
        excl |= ndi.binary_dilation(m.astype(bool), iterations=max(1, int(grow * ppm)))
    # Nostril openings: below the nose tip, between the alae.
    nostril = cv2.convexHull(np.round(pts[[98, 97, 2, 326, 327, 294, 64, 240, 460, 75, 305, 79, 309, 238, 458, 20, 250], :2]).astype(np.int32))
    m = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(m, nostril, 1)
    nos_rows = m.astype(bool)
    skin = face & ~excl & ~nos_rows
    if lab is not None:
        # Remove hair and other non-skin inside the face outline: pixels whose
        # chromaticity (a*, b*) is far from the skin's, judged against the
        # central face. A closing first fills freckle-sized holes so freckles
        # themselves are never removed.
        core = skin & (np.hypot(*(np.mgrid[0:h, 0:w][::-1] - pts[NOSE_TIP, :2, None, None])) < 45 * ppm)
        ab = lab[..., 1:][core]
        mu = np.median(ab, 0)
        cov = np.cov((ab - mu).T) + np.eye(2) * 1.0
        inv = np.linalg.inv(cov)
        dab = lab[..., 1:] - mu
        md = np.sqrt(np.einsum('...i,ij,...j->...', dab, inv, dab))
        darkL = lab[..., 0] < np.median(lab[..., 0][core]) - 35
        bad = (md > 4.5) | darkL
        bad = ndi.binary_opening(bad, iterations=max(1, int(1.5 * ppm)))
        bad = ndi.binary_dilation(bad, iterations=max(1, int(1.0 * ppm)))
        skin &= ~bad

    # Face frame coordinates in mm, origin at the nose tip.
    yy, xx = np.mgrid[0:h, 0:w]
    rel = np.stack([xx - pts[NOSE_TIP, 0], yy - pts[NOSE_TIP, 1]], -1)
    u = (rel @ geo["ex"]) / ppm
    v = (rel @ geo["ey"]) / ppm

    def fv(i):
        d = pts[i, :2] - pts[NOSE_TIP, :2]
        return float(d @ geo["ex"] / ppm), float(d @ geo["ey"] / ppm)

    brow_v = np.mean([fv(i)[1] for i in BROW_TOP])
    eye_low_v = np.mean([fv(R_EYE_LOW)[1], fv(L_EYE_LOW)[1]])
    eye_u = abs(fv(R_EYE_LOW)[0]) * 0.5 + abs(fv(L_EYE_LOW)[0]) * 0.5
    subn_v = fv(SUBNASALE)[1]
    mouth_top_v = fv(MOUTH_TOP)[1]
    mouth_bot_v = fv(MOUTH_BOTTOM)[1]
    mouth_u = 0.5 * (abs(fv(MOUTH_R)[0]) + abs(fv(MOUTH_L)[0]))
    ala_u = 0.5 * (abs(fv(64)[0]) + abs(fv(294)[0]))
    root_v = fv(NOSE_ROOT)[1]

    nose = _fill((h, w), pts[NOSE_OUTLINE, :2]) | nos_rows
    au = np.abs(u)
    reg = np.full((h, w), -1, np.int16)

    def put(name, cond):
        sel = (reg < 0) & cond
        reg[sel] = REGIONS.index(name)

    put("nose_tip", nose & (np.hypot(u, v) < 7.0))
    put("nose_wing", nose & (au > 0.55 * ala_u) & (v < 6.0))
    put("nose_bridge", nose & (v > 0.45 * root_v))
    put("nose_side", nose)
    put("forehead", (v > brow_v + 2) & (au < eye_u + 5))
    put("temple", (v > eye_low_v - 5))
    put("upper_lip", (v <= subn_v) & (v > mouth_top_v) & (au < mouth_u + 3))
    put("chin", (v < mouth_bot_v) & (au < mouth_u + 8))
    put("jaw", (v < mouth_top_v))
    put("under_eye", (v > eye_low_v - 16) & (au > ala_u))
    put("inner_cheek", (au < eye_u + 6))
    put("outer_cheek", np.ones((h, w), bool))
    reg[~skin] = -1
    return skin, reg, dict(u=u, v=v)


def area_factor(shape, pts):
    """Per-pixel ratio of skin-surface area to image area, from landmark depth."""
    h, w = shape
    fac = np.ones((h, w), np.float32)
    tri_id = np.full((h, w), -1, np.int32)
    for k, (a, b, c) in enumerate(TRIS):
        p2 = pts[[a, b, c], :2]
        p3 = pts[[a, b, c], :]
        e1, e2 = p2[1] - p2[0], p2[2] - p2[0]
        a2 = 0.5 * abs(e1[0] * e2[1] - e1[1] * e2[0])
        a3 = 0.5 * np.linalg.norm(np.cross(p3[1] - p3[0], p3[2] - p3[0]))
        if a2 < 1e-6:
            continue
        f = min(a3 / a2, 4.0)  # cap at 4 (75 deg) to avoid silhouette blow-ups
        poly = np.round(p2).astype(np.int32)
        x0, y0 = poly.min(0)
        x1, y1 = poly.max(0) + 1
        x0, y0 = max(x0, 0), max(y0, 0)
        if x1 <= x0 or y1 <= y0:
            continue
        sub = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.fillConvexPoly(sub, poly - [x0, y0], 1)
        sel = sub.astype(bool)
        fac[y0:y1, x0:x1][sel] = f
        tri_id[y0:y1, x0:x1][sel] = k
    return fac, tri_id


def srgb_to_linear(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def _disc(r):
    r = max(1, int(round(r)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def measure(rgb, pts, geo, keep_maps=False, abs_t=ABS_T):
    """Detect freckles. rgb uint8; pts landmarks for this image; geo from face_geometry
    (px_per_mm must match this image)."""
    h, w = rgb.shape[:2]
    ppm = geo["px_per_mm"]
    f = rgb.astype(np.float32) / 255.0
    lab = skcolor.rgb2lab(f).astype(np.float32)
    skin, reg, frame = masks_and_regions((h, w), pts, geo, lab)
    fac, _ = area_factor((h, w), pts)
    L = lab[..., 0]
    Y = (srgb_to_linear(f) @ np.array([0.2126, 0.7152, 0.0722], np.float32)).astype(np.float32)

    # Skin estimate: grey closing with a 6.5 mm disc. Outside the skin, fill
    # with the skin median so masks do not leak dark structure in.
    med_L = float(np.median(L[skin]))
    Lf = np.where(skin, L, med_L).astype(np.float32)
    close = cv2.morphologyEx(Lf, cv2.MORPH_CLOSE, _disc(CLOSE_MM / 2 * ppm))
    tophat = np.clip((close - Lf) / np.maximum(close, 1), 0, None)

    # Local median skin lightness over ~8 mm, computed at a coarse scale.
    s = max(1, int(ppm * 0.5))  # ~0.5 mm cells
    small = cv2.resize(Lf, (max(1, w // s), max(1, h // s)), interpolation=cv2.INTER_AREA)
    k = max(3, int(8 / 0.5) | 1)
    med_small = ndi.median_filter(small, size=k)
    med_loc = cv2.resize(med_small, (w, h), interpolation=cv2.INTER_LINEAR)
    Ys = np.where(skin, Y, np.median(Y[skin])).astype(np.float32)
    Ysmall = cv2.resize(Ys, (max(1, w // s), max(1, h // s)), interpolation=cv2.INTER_AREA)
    Ymed = cv2.resize(ndi.median_filter(Ysmall, size=k), (w, h), interpolation=cv2.INTER_LINEAR)
    lab_small = cv2.resize(np.where(skin[..., None], lab, np.median(lab[skin], 0)).astype(np.float32),
                           (max(1, w // s), max(1, h // s)), interpolation=cv2.INTER_AREA)
    lab_med = np.stack([cv2.resize(ndi.median_filter(lab_small[..., c], size=k), (w, h),
                                   interpolation=cv2.INTER_LINEAR) for c in range(3)], -1)

    # Per-channel local medians in linear RGB, for the melanin colour test.
    lin = srgb_to_linear(f).astype(np.float32)
    lin_s = np.where(skin[..., None], lin, np.median(lin[skin], 0)).astype(np.float32)
    lin_small = cv2.resize(lin_s, (max(1, w // s), max(1, h // s)), interpolation=cv2.INTER_AREA)
    lin_med = np.stack([cv2.resize(ndi.median_filter(lin_small[..., c], size=k), (w, h),
                                   interpolation=cv2.INTER_LINEAR) for c in range(3)], -1)

    texture_offset = float(np.median(((close - Lf) / close)[skin]))
    # Texture sigma: robust spread of a 1 mm high-pass of L*, relative.
    hp = (Lf - cv2.GaussianBlur(Lf, (0, 0), max(0.5, 1.0 * ppm))) / med_L
    # One-sided: use only the bright side, which freckles do not reach, so a
    # densely freckled face does not raise its own threshold.
    hps = hp[skin]
    c0 = np.median(hps)
    sig = float(1.4826 * np.median(hps[hps > c0] - c0))
    thr = max(abs_t, 3 * sig)

    # Local texture: rms of the bright side of the high-pass over ~6 mm, so a
    # rough or grainy patch needs a stronger spot. For Gaussian texture
    # E[(x+)^2] = sigma^2 / 2.
    win = max(3, int(6 * ppm) | 1)
    hpp = np.where(skin, np.clip(hp - c0, 0, None), 0).astype(np.float32)
    num = cv2.boxFilter(hpp ** 2, -1, (win, win), normalize=False)
    den = cv2.boxFilter(skin.astype(np.float32), -1, (win, win), normalize=False)
    sig_loc = np.sqrt(2 * num / np.maximum(den, 1)).astype(np.float32)
    sig_loc = np.where(den > 0.2 * win * win, sig_loc, sig)
    thr_map = np.maximum(abs_t, LOCAL_K * sig_loc) if LOCAL else np.full_like(sig_loc, thr)
    if REF == "median":
        # Darker than the local median skin, and also below the closing so
        # that slow shading is not taken for a spot.
        dk_map = np.clip((med_loc - Lf) / np.maximum(med_loc, 1), 0, None)
        cand = (dk_map > thr_map) & (tophat > thr_map) & skin
    else:
        cand = (tophat > thr_map) & skin
    lab_id, n = ndi.label(cand)
    out = []
    if n:
        objs = ndi.find_objects(lab_id)
        for i, sl in enumerate(objs, start=1):
            m = lab_id[sl] == i
            area_px = int(m.sum())
            if area_px < 1:
                continue
            ys, xs = np.nonzero(m)
            ys = ys + sl[0].start
            xs = xs + sl[1].start
            af = float(np.mean(fac[ys, xs]))
            d_img = 2 * math.sqrt(area_px / math.pi) / ppm
            d = d_img * math.sqrt(af)
            if not (MIN_D_MM <= d <= MAX_D_MM) or d_img * ppm < MIN_PX:
                continue
            if area_px >= 5:
                cov = np.cov(np.stack([xs, ys]).astype(float))
                ev = np.sort(np.linalg.eigvalsh(cov))
                elong = math.sqrt(ev[1] / max(ev[0], 1e-6))
            else:
                elong = 1.0
            if elong > MAX_ELONG:
                continue
            cy, cx = int(round(ys.mean())), int(round(xs.mean()))
            r = int(reg[cy, cx]) if skin[cy, cx] else -1
            if r < 0:
                continue
            dk_med = (med_loc[ys, xs] - L[ys, xs]) / med_loc[ys, xs]
            dk_close = tophat[ys, xs]
            yloss = 1 - Y[ys, xs] / Ymed[ys, xs]
            dlab = lab[ys, xs].mean(0) - lab_med[cy, cx]
            pk = int(np.argmax(dk_med))
            # Relative light loss per channel over the darker half of the blob.
            core = dk_med >= np.median(dk_med)
            loss = 1 - lin[ys[core], xs[core]].mean(0) / np.maximum(lin_med[cy, cx], 1e-4)
            mel = float((loss[2] - loss[0]) / max(loss[1], 1e-3))
            out.append(dict(
                x=cx, y=cy, region=REGIONS[r], d=d, d_img=d_img, area_fac=af, elong=elong,
                peak_med=float(dk_med.max()), mean_med=float(dk_med.mean()),
                peak_close=float(dk_close.max()), peak_Y=float(yloss.max()), mean_Y=float(yloss.mean()),
                dL=float(dlab[0]), da=float(dlab[1]), db=float(dlab[2]),
                peak_da=float(lab[ys[pk], xs[pk], 1] - lab_med[cy, cx, 1]),
                peak_db=float(lab[ys[pk], xs[pk], 2] - lab_med[cy, cx, 2]),
                snr=float(dk_close.max() / max(float(sig_loc[cy, cx]), 1e-4)),
                lossR=float(loss[0]), lossG=float(loss[1]), lossB=float(loss[2]), mel=mel,
            ))

    # Region areas on the skin surface, in cm^2.
    px_mm2 = 1.0 / ppm ** 2
    areas = {}
    for k_, name in enumerate(REGIONS):
        sel = reg == k_
        areas[name] = float(fac[sel].sum() * px_mm2 / 100.0)
    res = dict(freckles=out, areas=areas, thr=thr, sigma=sig, texture_offset=texture_offset,
               med_L=med_L, skin_cm2=float(fac[skin].sum() * px_mm2 / 100.0),
               spec_frac_tip=float(np.mean(L[reg == REGIONS.index("nose_tip")] > 95)) if np.any(reg == REGIONS.index("nose_tip")) else float("nan"))
    if keep_maps:
        res["maps"] = dict(skin=skin, reg=reg, tophat=tophat, L=L, frame=frame, fac=fac)
    return res


def summarise(res):
    fr = res["freckles"]
    total = res["skin_cm2"]
    s = dict(n=len(fr), skin_cm2=total, density=len(fr) / total if total else float("nan"),
             thr=res["thr"], texture_offset=res["texture_offset"])
    if not fr:
        return s
    d = np.array([f["d"] for f in fr])
    pk = np.array([f["peak_med"] for f in fr])
    mn = np.array([f["mean_med"] for f in fr])
    s.update(
        d5=float(np.percentile(d, 5)), d50=float(np.median(d)), d95=float(np.percentile(d, 95)),
        gt1=float(np.mean(d > 1.0)),
        dark50=float(np.median(pk)), dark95=float(np.percentile(pk, 95)),
        darkY50=float(np.median([f["peak_Y"] for f in fr])),
        even=float(np.median(mn / np.maximum(pk, 1e-6))),
        rho_size_dark=float(stats.spearmanr(d, pk).statistic) if len(fr) > 5 else float("nan"),
        hue=float(np.degrees(np.arctan2(np.median([f["db"] for f in fr]), np.median([f["da"] for f in fr])))),
    )
    reg_d = {}
    for name, a in res["areas"].items():
        if a > 0.3:
            reg_d[name] = sum(1 for f in fr if f["region"] == name) / a
    s["region_density"] = reg_d
    s["region_ratio"] = {k: v / s["density"] for k, v in reg_d.items()} if s["density"] else {}
    return s


def degrade(rgb, scale, quality=85, sampling="420"):
    """Downsample by `scale` (<1) with area averaging, then JPEG round trip."""
    h, w = rgb.shape[:2]
    if scale < 1:
        small = cv2.resize(rgb, (int(round(w * scale)), int(round(h * scale))), interpolation=cv2.INTER_AREA)
    else:
        small = rgb.copy()
    if quality is None:
        return small
    samp = {"420": cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420, "444": cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444}[sampling]
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(small, cv2.COLOR_RGB2BGR),
                           [cv2.IMWRITE_JPEG_QUALITY, quality, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, samp])
    return cv2.cvtColor(cv2.imdecode(buf, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


def scaled(pts, geo, scale):
    p = pts.copy()
    p[:, :3] *= scale
    g = dict(geo)
    g["px_per_mm"] = geo["px_per_mm"] * scale
    g["face_w_px"] = geo["face_w_px"] * scale
    return p, g


def load_rgb(path, max_side=None):
    bgr = cv2.imread(path, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"cannot read {path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    return rgb


def jdump(obj, path):
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1, default=float)
