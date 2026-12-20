# Supervisor review: "Measured Freckle Distributions on Real Faces and Their Reproduction in a Procedural Skin Layer"

Reviewed: `site/freckle-distributions.html` as published (text, Table 1, Table 2, Figure 1, Figure 2).
Not reviewed: git history, the app's freckle-layer code, the detector code. Where I say something about the method, I am going only on what the text says.

Goal stated by the owner: position the report as a summary of research that is useful when implementing procedural freckle generation.

---

## 1. Verdict

**Not ready to be cited, and not yet useful as an implementation guide.** It is an interesting measurement note, but the main claims are not separated from the limits of the measurement.

1. **The paper has no references.** It makes biological claims (what freckles are, where they sit) and method choices (top-hat detection, circular harmonics, a clumping field). None of them is tied to prior work. A "summary of research" cannot have an empty bibliography.
2. **The image resolution is too low for the size, shape and evenness claims, and probably for the size–darkness finding too.** This is the most serious problem. Several headline results, and at least one design decision ("Large ones paler = 0"), may come from the camera and not from the skin.
3. **The nose result goes against the dermatology literature and against the paper's own Figure 2.**
4. **The clustering ("bunching") is built into the generator but never measured.**
5. **The validation is circular, with one photo per preset.** Table 2 shows the fits are off by up to about 55%.
6. **Section 4 is release notes, not research.** For the stated goal, it should become an implementation recipe.

Each point is explained below, with what would fix it.

---

## 2. Major issues

### M1. The measurement is at the resolution floor

The inclusion rule is "a face at least 350 pixels wide, turned less than 50°". A face is about 13–15 cm across, so at the floor:

| | value |
|---|---|
| Skin per pixel at 350 px | ≈ 0.4 mm |
| …at a 50° turn, across the turn (cos 50° ≈ 0.64) | ≈ 0.6 mm |
| Smallest accepted freckle, 0.3 mm | **under 1 pixel** |
| Median freckle, 0.61 mm | ≈ 1.5 pixels |
| 95th percentile, 2.0 mm | ≈ 5 pixels |

At 1–3 pixels a spot's measured diameter, its contrast, its "evenness" (mean over peak) and its outline (asymmetry, raggedness) are set mostly by the lens blur, demosaicing and JPEG. They say little about the freckle. So:

- **The 0.3 mm lower limit and the 5th percentile (0.33 mm) are not measurements.** The size distribution is cut off by the detector. It is not "predominantly small" in any proven sense.
- **Evenness 0.93** is what any blurred 1–2 pixel blob gives. It cannot be read as "evenly pigmented".
- **Outline asymmetry 0.14 and raggedness 0.40 (× radius)** cannot be measured on a 3-pixel spot.

**Fix (required):**
1. Report the pixel scale (mm per pixel) of every photograph. Stratify Table 1 by it. If the median size goes down as the resolution goes up, the median is a resolution artefact.
2. **Do an injection–recovery test.** The authors already have a generator with known ground truth. Draw freckles of known size, darkness and position on real skin crops (or on the renders). Blur them, downsample them and JPEG them to match each photograph. Then run the detector. This gives the detection efficiency and the size and contrast bias as a function of size, darkness, region and resolution. It is standard practice in astronomy for exactly this problem. Every number in Table 1 should be corrected with it, or at least come with it.
3. Give shape and evenness only for spots at least ~5 pixels across.

### M2. The finding "larger freckles are darker" is probably an artefact, and a design decision rests on it

The abstract presents this as a finding "contrary to our initial assumption". Section 3 then sets "Large ones paler" to 0 because of it. Two simpler explanations are not ruled out:

- **Partial volume.** A spot smaller than the blur is spread over more pixels and loses peak contrast. A small spot *must* measure paler than a large spot of the same pigment. A rank correlation of +0.41 is what you would expect from this effect alone.
- **Contamination by other lesions.** The large, dark tail (95th percentile 2.0 mm, up to 6 mm accepted) is where melanocytic naevi (moles) and solar lentigines live. Lentigines are larger and more sharply defined than ephelides (Praetorius, Sturm & Steingrimsson 2014). Clinical studies use a 2 mm cut point between freckle and naevus (Framingham SONIC study, see refs). The text removed "age spots" by inspection, but does not say how moles and lentigines were told apart from freckles.

**Fix:** Recompute the correlation after the injection–recovery correction, and only for spots ≥ 5 pixels. Report it with and without spots > 2 mm. Until then, the "contrary to our initial assumption" sentence should come out of the abstract, and the "Large ones paler" default should be called a choice, not a measurement.

### M3. Colour is measured in uncalibrated, compressed sRGB

All photographs are web JPEGs with unknown white balance, unknown tone curve, and usually 4:2:0 chroma subsampling. With 4:2:0, chroma is stored at half the resolution in each direction. A 1–2 pixel freckle has almost no colour information of its own. So:

- **"Chroma gained per unit of darkening, faint 0.56 / darkest 0.35"** and **"colour levels off as it darkens"** may come from chroma subsampling, from the tone curve compressing the shadows, or from CIELAB chroma itself falling as L* falls. None of these is excluded. The units are also not given.
- **"Darkness, % below the skin's median"**: the paper does not say % of what. L*? Linear luminance Y? sRGB value? These give different numbers. In gamma-encoded sRGB, "8% darker" is about 17–18% darker in linear light.
- **Hue 43°** is plausible for a melanin increase, but a single photograph's white balance can move it by many degrees. No spread across people is given.
- **"Colour spread" (SD of a\* on the cheeks)** measures the redness variation of the skin, not the freckles. The text admits that it differs because the photographs' "skin varies in redness on its own". So it is a poor fitting target.

**Fix:** Work in linearised RGB, or better, in an optical-density / chromophore space. The standard method is Tsumura et al. (SIGGRAPH 2003). It removes shading and separates melanin and haemoglobin components by ICA in optical density. A freckle is then a local rise in the melanin component. That is also what a generator should add. Report the skin's own colour per face, for example as ITA (Chardon et al. 1991), so that freckle contrast can be scaled with skin tone. Measure colour only on freckles ≥ ~4 pixels, where chroma subsampling no longer dominates.

### M4. The nose result goes against the literature and the paper's own figure

The paper says the nose tip (0.44) and nose wings (0.42) are among the sparsest regions. Every clinical description I found says the opposite: ephelides sit "particularly on the nose and cheeks" (DermNet), and "usually start in the middle of the face" (Ohio State). **Figure 2, rows 3 and 4, show real faces with clearly freckled nose tips and wings.** The matching Clementine and William renders have almost clean noses.

The paper itself says an earlier detector "missed most freckles on the nose". That shows the nose is where this method is fragile. Likely causes that are not ruled out:

- specular highlights on the nose tip, which raise the local "skin" estimate and hide spots;
- strong curvature and foreshortening, where the 6.5 mm closing disc, measured in the image, covers very different skin areas;
- contour and powder makeup, which is applied to the nose most of all;
- stretching of the mesh's UV map on the nose.

**Fix:** Report the detection efficiency per region from the injection–recovery test (M1). Correct the density map with it. If the nose is still sparse after that, say so and discuss why it disagrees with the clinical literature. Until then, the generator's "Nose 0.3" default is stacking a second reduction on a measurement that is already in doubt.

### M5. The sample is small and biased in ways that matter for freckles

- **24 people, 34 photographs.** Table 1 gives medians and ranges but **no confidence intervals**. Use a bootstrap over people.
- **Public figures and event photos.** Three of the four real crops in Figure 2 show lipstick. Foundation, concealer and retouching lower the freckle count and contrast unevenly across the face. This is a confound of the same size as the effects measured. Say how many photographs show makeup, and report results with and without them.
- **Freckles change with the season and with age.** They darken in summer and fade in winter (Mayo Clinic, Cleveland Clinic), and they start in early childhood (Ohio State). The photographs mix seasons and ages, and this is not recorded.
- **Mostly fair-skinned, red-haired.** This is said, which is good. But a generator will be used on every skin tone. Freckling also occurs in East Asian populations, with different MC1R variants (Yamaguchi et al. 2012; the Japanese GWAS in *Scientific Reports* 2018). The report should say that its density and contrast numbers should not be applied to darker skin as they are.

### M6. The density model may be overfitted, and Figure 1 shows an artefact

- **35 circular-harmonic coefficients from 24 people**, with no cross-validation. Fit on half the people, test the log-likelihood on the other half, and pick the number of coefficients that way.
- **Figure 1 shows a bright arc along the top of the forehead.** That is exactly the region the text says "lies above the fitted mesh" and is "extrapolated". Holding the value at the 75 mm radius has produced a hotspot where there is no data. Meanwhile the text calls the forehead "close to average". The right panel then puts a visible cluster of freckles there.
- **Figure 1 has no colour bar.** The reader cannot read off the relative densities that Section 2 quotes.
- **Symmetry is imposed.** That is a fair choice for a generator, but the measured left/right difference should be reported, so readers know what it costs.

### M7. Clustering is implemented but never measured

Section 4 replaces a minimum gap with "a clumping field averaged to one over a few millimetres". Section 2 says nothing about clustering. There is no pair-correlation function, no Ripley's K, and no nearest-neighbour statistic. So the reader cannot tell whether real freckles clump, at what scale, or how strongly.

This is the gap that matters most for a generator. The tools exist:

- **Measure** with the inhomogeneous pair-correlation function or K-function, which separates clustering from the uneven density (Baddeley, Møller & Waagepetersen 2000).
- **Model** with a log-Gaussian Cox process. Its pair correlation is exp(covariance of the Gaussian field), so a fitted correlation gives the generator's clumping parameters directly. Or use a Thomas cluster process, which has two easy-to-read parameters: cluster spread and cluster count. Both work with a spatially varying intensity, which is the density map here.
- **Synthesise** to match a measured pair-correlation, for example Öztireli & Gross (2012). For spots of different sizes that may touch or overlap, use Ecormier-Nocca et al. (2019).
- **Mark correlation:** do big freckles sit next to big freckles? This is needed before size can be drawn independently of position.

### M8. Validation is circular and too small

- Each preset is fitted to **one** photograph, with the **same** detector that is then used to show the fit is good. There is no held-out face.
- Even so, the fits are off. Table 2 gives real / ours densities of **2.5 / 3.9 (Mild)** and **10.3 / 7.3 (Full-on)**. Mild "was fitted by eye".
- **Amount does not map to density.** Amount 2 → 3.9/cm², Amount 22 → 3.9/cm², Amount 20 → 6.2/cm², Amount 40 → 7.3/cm². An implementer cannot learn from this what Amount means.
- **The preset names do not follow the data.** "Subtle" (3.9/cm²) is denser than "Mild" (2.5/cm²) and denser than the median person (2.4/cm²). The median darkness also does not rise from Subtle to Full-on (8.0, 13.5, 9.5, 11.6). The text says the photographs range "from faint to dense", but Table 2 does not show that order.
- There is **no perceptual test**. For a synthesis method, the claim that matters is that people cannot tell the result from a real face. A small two-alternative forced-choice test (real crop or render, at matched resolution, lighting and view) would test that directly. Figure 2 does not, because the renders have a different view, a different light and a dark background.

### M9. Internal inconsistencies and missing definitions

- **25% of measured freckles are larger than 1 mm** (Table 1), but Section 4 says the layer now makes "around a third" larger than 1 mm. One of the two is wrong, or the reason for the gap must be given.
- **Two different references for darkness.** Detection uses "4% and 3σ below the skin estimate" (the closing). Darkness is reported against the skin's median, and the two differ by 1–13% per face. On the most textured face, a spot 4% below the closing is still about 9% *above* the median. So what passes detection differs from face to face. State which criterion does the work.
- **The metric scale is not explained.** Every number in mm and per cm² depends on how the mesh is scaled. Which mesh is it? (If it is MediaPipe's canonical face, that model's units are cm, but one average head size is used for everyone.) People's faces differ in size by roughly ±5–10%, and density goes with the square of that.
- **"Not elongated"** has no threshold. It also removes merged freckles, which Figure 2 row 4 shows plenty of. That biases the size and clumping results against dense faces.
- **The mesh, the face parser and the renderer are not named.** "Clementine" and "William" are not described. The reader cannot tell whether they are 3D renders, generated photos, or something else.

### M10. Form

- **No references** (see Section 4 of this review for a starting list).
- **No data or code.** For an implementer, the most useful thing in this study is the density map. It should be released as a texture in a named, standard UV layout (MediaPipe or FLAME), together with the per-person tables.
- **Section 4 is release notes** ("Layers saved before these changes are drawn as before…"). It belongs on the What's New page. In a research summary it should become a method description, as in Section 3 of this review.
- The **credits name identifiable people, and the paper analyses their skin.** The licences allow it, but think about whether named celebrities are needed. Anonymous CC0 or consented photographs would avoid the question.

---

## 3. What is useful to an implementer today

Despite the above, some results transfer, once they are labelled honestly:

| Result | Usable as | Caveat |
|---|---|---|
| Regional density ratios (cheek beside nose 1.4, below eye 1.3, chin 0.65) | relative weights for a density texture | nose values doubtful (M4); upper forehead extrapolated (M6) |
| Overall density 2.4/cm², range 1–12.5 | sensible range for a density slider | resolution-limited, so a lower bound (M1) |
| Size: median 0.61 mm, 95th 2.0 mm, 25% > 1 mm | see below: these three numbers fit a lognormal | lower tail censored (M1) |
| Contrast ~8% below the skin, 95th 15% | a starting range for darkness | colour space not stated (M3) |
| Colour shift hue ≈ 43° (orange-brown) | direction of the colour change | better done as a melanin increase (M3) |

**A check that works in the paper's favour.** A lognormal fitted to the median (0.61 mm) and 95th percentile (2.0 mm) has σ = ln(2.0/0.61)/1.645 ≈ 0.72. It predicts 25% above 1 mm, which is exactly what Table 1 measures. It predicts a 5th percentile of 0.19 mm, while 0.33 mm was measured. That is what you would expect if everything below the 0.3 mm limit is missing. So the paper could state: *sizes follow a lognormal with median ≈ 0.6 mm and σ ≈ 0.7, left-truncated by the detector.* That is a far more useful sentence for an implementer than three percentiles. Note that it **contradicts** the "a third over 1 mm" in Section 4.

---

## 4. Literature to add, and what each contributes

The report cites nothing. These are the works I would expect a reader to ask about. "Abstract only" means I confirmed the paper and its main claim but did not read the full text.

### What freckles are
- **Bastiaens et al. 2001**, *Hum. Mol. Genet.*, "The melanocortin-1-receptor gene is the major freckle gene". MC1R variants explain about 60% of ephelides. Carriers of one or two variants have about 3× and 11× the odds. (Abstract only.) Use: the background section, and why freckling goes with red hair and fair skin. https://pubmed.ncbi.nlm.nih.gov/11487574/
- **Praetorius, Sturm & Steingrimsson 2014**, *Pigment Cell Melanoma Res.* 27(3):339–350, "Sun-induced freckling: ephelides and solar lentigines". Ephelides are mostly genetic but brought out by sun. Lentigines come from sun damage. (Abstract only.) Use: the definitions, and the reason to exclude lentigines (M2). https://pubmed.ncbi.nlm.nih.gov/24517859/
- **Clinical references** for size and site: DermNet (usually < 3 mm, nose and cheeks), Cleveland Clinic (1–2 mm, can be larger, fade in winter), Medscape (1–5 mm). These should be compared with the measured median of 0.6 mm in the discussion. https://pro.dermnetnz.org/topics/ephelis · https://my.clevelandclinic.org/health/diseases/23091-freckles · https://img.medscape.com/pi/iphone/medscapeapp/html/A1119293-business.html
- **Yamaguchi et al. 2012** (Japanese MC1R and freckles) and the **2018 Japanese GWAS** in *Scientific Reports*. Use: freckling is not limited to fair European skin, and the genetics differ. https://researchonline.ljmu.ac.uk/id/eprint/8318/ · https://www.nature.com/articles/s41598-018-27145-2

### How freckling has been measured
- **"Development and Validation of a Total Body Photo-Numeric Freckling Density Scale"**, *Skin Res. Technol.* 2024, 30(10):e70081. A three-level freckling scale from 3D total-body photography. (Abstract only.) Use: a clinical scale that the presets could be mapped onto, which gives "Subtle / Medium / Full-on" an outside meaning. https://pmc.ncbi.nlm.nih.gov/articles/PMC11439887/
- **Framingham SONIC study**: a four-level visual freckling scale, and a 2 mm cut point between freckle and naevus. Use: M2. https://pmc.ncbi.nlm.nih.gov/articles/PMC2997330/
- **Colorado children's cohort**, *Cancer Epidemiol. Biomarkers Prev.* 2014. Facial freckling scores rose 1.75× from age 6 to 10, more in MC1R carriers. Use: age and sun as parameters a generator might expose. https://pmc.ncbi.nlm.nih.gov/articles/PMC3888435/
- **Probabilistic skin and freckle segmentation (2025, PMC)**. Skin by GMM, then an energy map for freckles. Use: the nearest published freckle detector, as a baseline to compare against. https://pmc.ncbi.nlm.nih.gov/articles/PMC12534388/
- **Lindeberg 1998**, "Feature detection with automatic scale selection". Use: the standard blob detector (scale-normalised Laplacian or determinant of Hessian). It gives size and contrast together and handles size better than a fixed top-hat disc. Worth comparing with the top-hat. https://people.kth.se/~tony/papers/cvap198.pdf

### Skin colour, as a generator should change it
- **Tsumura et al. 2003**, *ACM TOG* 22(3):770–779, "Image-based skin color and texture analysis/synthesis by extracting hemoglobin and melanin information in the skin". Removes shading, splits melanin and haemoglobin by ICA, and synthesises changes such as tanning. Use: the right space to *measure* freckle colour in (M3), and to *add* freckles in. https://www.mi.tj.chiba-u.jp/~tsumura/Tsumura/papers/TsumuraSig03.pdf
- **Donner et al. 2008**, *ACM TOG* 27(5), "A layered, heterogeneous reflectance model for acquiring and rendering human skin". Spatially varying chromophore maps per layer, from multispectral photographs. Use: freckles as melanin in the epidermis, not as a colour overlay. https://gfx.cs.princeton.edu/pubs/Donner_2008_ALH/donner08hskin.pdf
- **Jimenez et al. 2010**, *ACM TOG* 29(5), "A practical appearance model for dynamic facial color". Real-time skin from measured melanin and haemoglobin maps. Use: a practical renderer with a melanin map that a freckle layer would write into. https://www.iryoku.com/skincolor/
- **Aliaga et al. 2023**, *Comput. Graph. Forum* 42(4) (EGSR), "A hyperspectral space of skin tones for inverse rendering of biophysical skin properties", with code (Meta BioSkin). Melanin concentration maps from RGB. Use: a modern, open way to get melanin maps from photographs. https://diglib.eg.org/handle/10.1111/cgf14887 · https://github.com/facebookresearch/BioSkin
- **Chardon et al. 1991**, the Individual Typology Angle, ITA = arctan((L\* − 50)/b\*). Use: report the skin tone of each face, so contrast can be scaled with skin tone. (Not opened; definition confirmed via secondary sources, e.g. https://arxiv.org/pdf/2309.05148.)

### Placing the spots
- **Baddeley, Møller & Waagepetersen 2000**, inhomogeneous K-function and pair correlation. **Møller & Waagepetersen**: log-Gaussian Cox and Thomas cluster processes. Use: M7, measuring and modelling clumping on top of a varying density. Lecture notes: https://people.math.aau.dk/~rw/Talks/isc.pdf
- **Öztireli & Gross 2012**, *ACM TOG* 31(6), "Analysis and synthesis of point distributions based on pair correlation". Use: synthesise freckle positions that match a measured pair correlation. https://doi.org/10.1145/2366145.2366189
- **Ecormier-Nocca et al. 2019**, *Comput. Graph. Forum* 38(2):157–168, "Accurate synthesis of multi-class disk distributions". Extends this to disks of different size that may touch or overlap. Use: freckles have size, and bunched ones merge. https://people.cs.uct.ac.za/~Jgain/wp-content/papercite-data/pdf/ecormier-nocca2019.pdf
- **Lagae et al. 2010**, *Comput. Graph. Forum* 29(8):2579–2600, "A survey of procedural noise functions". Use: the clumping field, irregular freckle outlines, and anti-aliasing of sub-pixel spots (sparse-convolution and Gabor noise). https://scribblethink.org/Work/LLCDDELPZ10SPNF.pdf

### Learned and measured skin detail (alternatives and next steps)
- **Gruber et al. 2024**, *Comput. Graph. Forum*, "GANtlitz: ultra high resolution generative model for multi-modal face textures". 8K albedo, with freckles that vary in latent space, trained on under 100 scans. Use: the main learned alternative to a procedural layer. Its scans would also be far better measurement data than web photos. https://onlinelibrary.wiley.com/doi/full/10.1111/cgf.15039
- **Saito et al. 2017**, CVPR, "Photorealistic facial texture inference using deep neural networks". Infers mesoscale detail, including freckles, from one image. https://openaccess.thecvf.com/content_cvpr_2017/papers/Saito_Photorealistic_Facial_Texture_CVPR_2017_paper.pdf
- **Graham et al. 2013**, *Comput. Graph. Forum*, "Measurement-based synthesis of facial microgeometry". Pores and fine detail from 10 µm skin patches, by region. Use: the "micropores" future work. https://vgl.ict.usc.edu/Research/Microgeometry/
- **Kartynnik et al. 2019**, "Real-time facial surface geometry from monocular video on mobile GPUs" (MediaPipe Face Mesh; canonical model in cm). Use: cite the mesh if it is this one, and say how metric scale was set (M9). https://arxiv.org/abs/1907.06724
- **Practice baseline:** MB-Lab's skin editor has procedural freckles limited by a texture mask. Use: shows the common approach the paper improves on. https://mb-lab-docs.readthedocs.io/en/latest/skin_editor.html

**What I did not find:** a published, measured *spatial distribution* of facial freckles. Clinical work grades freckling as a whole. Graphics work learns it from scans or paints it. If that holds up after a proper search, it is the paper's real contribution. It is worth saying so carefully, once the measurement holds up.

---

## 5. Suggested structure for the repositioned paper

Title along the lines of: *Procedural Freckles: What the Literature and Real Faces Say, and How to Generate Them.*

1. **What freckles are.** Ephelides, lentigines and naevi. Genetics, sun, season, age. Clinical size and site.
2. **How they have been measured.** Clinical scales, image detectors, chromophore separation.
3. **Measurements on real faces.** The present study, with resolution limits stated, detection efficiency from injection–recovery, bootstrap intervals, and clumping measured.
4. **A generator, step by step.** This replaces the current Section 4.
   1. *Density:* a texture in a named UV layout, released with the paper.
   2. *Positions:* an inhomogeneous Cox (or Thomas) process on that density, with the measured clumping scale.
   3. *Size:* lognormal, median ≈ 0.6 mm, σ ≈ 0.7, possibly conditional on region.
   4. *Darkness:* conditional on size, *after* the partial-volume correction. Scaled with skin tone (ITA).
   5. *Colour:* a local melanin increase in a chromophore model, not an sRGB multiply.
   6. *Shape:* discs perturbed by noise. Merge neighbours that touch.
   7. *Rendering:* write into albedo or melanin before shading. Pre-filter spots below a pixel.
   8. *Controls:* density, contrast, size, clumping, season. Map the presets onto a published clinical scale.
5. **Validation.** Held-out faces, matched resolution and lighting, and a small perceptual test.
6. **Limitations.**
7. **References.**

---

## 6. Smaller points

- The abstract says freckles were measured "on the skin surface" in mm. Say once, early, that this means after mapping through the mesh at an assumed head size.
- Table 2's darkness column ("8.0, 13.7 / 7.4, 16.5") is hard to read. Use separate columns for median and 95th, real and ours.
- Figure 1, right: say what the marker size encodes, and whether it is to scale.
- Figure 2: crop the renders to the same view and lighting as the photograph, or say why they differ. As it is, the reader compares lighting, not freckles.
- "It should be noted that an earlier version of the detector…" belongs in a methods footnote, or with the region-efficiency result (M4).
- "Contrary to our initial assumption": either cite where the assumption came from or drop it.
