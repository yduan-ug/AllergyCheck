# Data spike: 40 candidate medicines

Prepared 2026-12-24. Status: final 20 chosen, see "Final 20 for the spike". The other 20 stay as reserves.

## How to read this

- The list is organised by cross-reactivity family, because the spike has to show that sections 4.3, 4.5 and 6.1 can be parsed for products whose check result depends on a class relationship, not only on an exact ingredient match.
- "Why it is in the list" says what parsing or rule behaviour the product exercises. It is a summary of the sources at the bottom, written by Claude. It has not been reviewed by a clinician and it is not a rule. Every row that later goes into `cross_reactivity_rule` still needs its own source document and passage (hard rule 6).
- "Expected source" is where the SmPC and leaflet should be found. It is my expectation from general knowledge and was not verified product by product. Confirming it is the first job of the spike.
  - **EMA** means centrally authorised, so the documents come from the EMA website, which publishes its medicine and document lists as JSON files updated twice a day.
  - **National** means authorised country by country. For English text the practical EU sources are the Irish (HPRA) and Maltese registers. Most of the list is national, and that is deliberate: common medicines are almost all national, so a spike on EMA products alone would overstate how well ingestion works.
- Brand names are examples to help find a document. Checks run on substances, never on brands.

## A. Beta-lactam antibiotics (10)

| # | Substance | Example product | Route | Expected source | Why it is in the list |
|---|---|---|---|---|---|
| 1 | Amoxicillin | Amoxil | Oral | National | Aminopenicillin. Shares its R1 side chain with cefalexin and cefadroxil, the basis of a side-chain rule. |
| 2 | Amoxicillin + clavulanic acid | Augmentin | Oral | National | Two active substances in one product. |
| 3 | Phenoxymethylpenicillin | Calvepen | Oral | National | Plain penicillin, the usual "penicillin allergy" anchor. |
| 4 | Piperacillin + tazobactam | Tazocin | Injection | National | Injectable penicillin combination. |
| 5 | Cefalexin | Keflex | Oral | National | First-generation cephalosporin with an aminopenicillin-like side chain. Expected positive for a side-chain rule. |
| 6 | Cefuroxime | Zinnat | Oral | National | Second-generation cephalosporin with a different side chain from the aminopenicillins. |
| 7 | Ceftriaxone | Rocephin | Injection | National | Third-generation cephalosporin, injectable. |
| 8 | Cefazolin | Cefazolin (generic) | Injection | National | Reported to share no side chain with other beta-lactams. A test that the rule does not over-match on "cephalosporin". |
| 9 | Meropenem | Meronem | Injection | National | Carbapenem. Separate sub-class with its own SmPC wording about other beta-lactams. |
| 10 | Aztreonam | Cayston | Inhaled (nebuliser) | EMA | Monobactam, shares a side chain with ceftazidime. Also covers the inhaled route. |

## B. NSAIDs and related analgesics (10)

| # | Substance | Example product | Route | Expected source | Why it is in the list |
|---|---|---|---|---|---|
| 11 | Ibuprofen | Nurofen | Oral, OTC | National | Most common OTC NSAID. Its SmPC 4.3 names aspirin and other NSAIDs. |
| 12 | Acetylsalicylic acid | Aspirin | Oral, OTC | National | Reference strong COX-1 inhibitor. Naming problem: "aspirin" versus "acetylsalicylic acid". |
| 13 | Naproxen | Naprosyn | Oral | National | Second propionic acid NSAID. |
| 14 | Diclofenac | Voltarol Emulgel | Topical gel, OTC | National | Covers the cream or gel route. Tests whether a topical product carries the same class wording. |
| 15 | Meloxicam | Mobic | Oral | National | Preferential COX-2 inhibitor. |
| 16 | Celecoxib | Celebrex | Oral | National | Selective COX-2 inhibitor that also has a sulfonamide group. Sits in two families at once. |
| 17 | Etoricoxib | Arcoxia | Oral | National | Selective COX-2 inhibitor without a sulfonamide group. The contrast case for 16. |
| 18 | Paracetamol | Panadol | Oral, OTC | National | Weak COX inhibitor, usually handled apart from NSAIDs. Tests that it is not swept into the NSAID class. |
| 19 | Metamizole | Novalgin | Oral, injection | National (for example DE, ES, PL) | Pyrazolone. Not authorised in every member state, so it tests a non-English source and a product that will not resolve everywhere. |
| 20 | Ibuprofen + pseudoephedrine | Nurofen Cold and Flu | Oral, OTC | National | An NSAID hidden in a cold remedy. Tests resolution of a combination OTC product to its substances. |

## C. Opioids (8)

| # | Substance | Example product | Route | Expected source | Why it is in the list |
|---|---|---|---|---|---|
| 21 | Morphine | Oramorph, MST | Oral, injection | National | Natural opiate. |
| 22 | Codeine + paracetamol | Solpadeine | Oral, pharmacy sale | National | Opioid inside a combination product. |
| 23 | Oxycodone | OxyNorm | Oral | National | Semi-synthetic, structurally close to morphine. |
| 24 | Hydromorphone | Palladone | Oral | National | Semi-synthetic. |
| 25 | Buprenorphine | BuTrans | Transdermal patch | National | Semi-synthetic, patch route. |
| 26 | Fentanyl | Durogesic | Transdermal patch | National | Synthetic (phenylpiperidine). |
| 27 | Tramadol | Zydol | Oral | National | Synthetic. Also has well-known interactions listed in 4.5. |
| 28 | Methadone | Methadone (generic) | Oral | National | Synthetic (diphenylheptane). |

## D. Sulfonamide group (7, plus celecoxib above)

| # | Substance | Example product | Route | Expected source | Why it is in the list |
|---|---|---|---|---|---|
| 29 | Sulfamethoxazole + trimethoprim | Septrin | Oral | National | The sulfonamide antibiotic. Anchor for "sulfa allergy". |
| 30 | Sulfasalazine | Salazopyrin | Oral | National | Metabolised to sulfapyridine, an antibiotic-type sulfonamide. |
| 31 | Silver sulfadiazine | Flamazine | Cream | National | Sulfonamide antibiotic as a cream. |
| 32 | Furosemide | Lasix | Oral, injection | National | Loop diuretic, a non-antibiotic sulfonamide. |
| 33 | Telmisartan + hydrochlorothiazide | MicardisPlus | Oral | EMA | Thiazide inside a blood pressure combination. |
| 34 | Gliclazide | Diamicron | Oral | National | Sulfonylurea. |
| 35 | Brinzolamide | Azopt | Eye drops | EMA | Carbonic anhydrase inhibitor, eye drop route. |

## E. Local anaesthetics (3)

| # | Substance | Example product | Route | Expected source | Why it is in the list |
|---|---|---|---|---|---|
| 36 | Lidocaine + prilocaine | EMLA | Cream | National | Two amide anaesthetics in a cream. |
| 37 | Articaine + adrenaline | Septanest | Dental injection | National | Amide anaesthetic. Adrenaline products commonly list a sulfite in 6.1, an excipient case. |
| 38 | Benzocaine | Throat lozenges (several brands) | Lozenge, OTC | National | Ester anaesthetic in an everyday OTC product. |

## F. Interaction partners (2)

| # | Substance | Example product | Route | Expected source | Why it is in the list |
|---|---|---|---|---|---|
| 39 | Warfarin | Warfarin (generic) | Oral | National | Pairs with ibuprofen, aspirin and co-trimoxazole for section 4.5 tests. |
| 40 | Methotrexate | Methotrexate (generic) | Oral, injection | National | Pairs with NSAIDs and co-trimoxazole for section 4.5 tests. |

## What the families teach, in one paragraph each

**Beta-lactams.** Cross-reactivity between penicillins and cephalosporins follows the R1 side chain more than the shared ring. Amoxicillin shares a side chain with cefalexin and cefadroxil, while cefazolin shares none. The review by Chaudhry and colleagues reports older estimates of up to 10% and newer data of about 2 to 5%. For the app this means a rule keyed on "cephalosporin" is too coarse, and the substance table needs a side-chain attribute.

**NSAIDs.** The EAACI classification (Kowalski and colleagues, 2013) separates cross-reactive types, driven by COX-1 inhibition and not by structure, from selective types, where one drug or one chemical group is the culprit. The app cannot tell which type a user has. That is an intake question, and when it is unanswered the result should stay with what the product document says.

**Opioids.** The page you sent groups them as natural (morphine, codeine), semi-synthetic (oxycodone, hydromorphone, buprenorphine) and synthetic (fentanyl, tramadol, methadone), and says the first two groups cross-react. That page cites no references, so it cannot be a rule source. A citable replacement is the 2026 review by Skov and colleagues, which also stresses that true IgE-mediated opioid allergy is very rare and that most labels are histamine release or side effects. I read only its abstract. The full text needs checking before any opioid rule is written.

**Sulfonamides.** The NHS Specialist Pharmacy Service guidance (rewritten September 2026) says cross-reactivity is expected between sulfonamide antibiotics, but is not expected between antibiotic and non-antibiotic sulfonamides. It also notes that manufacturers often contraindicate the non-antibiotic ones anyway. This family is the best test of the design, because the product document and the clinical evidence can disagree. The app should show what the cited document says and must not resolve the disagreement itself.

**Local anaesthetics.** They split into amides (lidocaine, prilocaine, articaine) and esters (benzocaine, procaine). The BSACI material also points at excipients such as parabens and sulfites, which is exactly what section 6.1 parsing is for.

## Coverage against the earlier criteria

- Families: 5 cross-reactivity families plus 2 interaction partners.
- OTC or pharmacy sale: 11, 12, 14, 18, 20, 22, 38.
- Injection: 4, 7, 8, 9, 37. Cream or gel: 14, 31, 36. Inhaled: 10. Patch: 25, 26. Eye drops: 35.
- Combination products: 2, 4, 20, 22, 29, 33, 36, 37.
- Interaction pairs: warfarin with ibuprofen or aspirin, methotrexate with co-trimoxazole or an NSAID.
- Still missing: the medicines behind your own allergy. Add them and they take priority over anything here.

## Final 20 for the spike

Chosen 2026-12-24. YD accepted the suggested cut. The medicines behind YD's own allergy are still to be added and take priority when they are.

| # | Substance | Family | Route | Expected source |
|---|---|---|---|---|
| 1 | Amoxicillin | Beta-lactam | Oral | National |
| 2 | Amoxicillin + clavulanic acid | Beta-lactam | Oral | National |
| 5 | Cefalexin | Beta-lactam | Oral | National |
| 8 | Cefazolin | Beta-lactam | Injection | National |
| 9 | Meropenem | Beta-lactam | Injection | National |
| 10 | Aztreonam | Beta-lactam | Inhaled | EMA |
| 11 | Ibuprofen | NSAID | Oral, OTC | National |
| 12 | Acetylsalicylic acid | NSAID | Oral, OTC | National |
| 14 | Diclofenac | NSAID | Topical gel, OTC | National |
| 16 | Celecoxib | NSAID and sulfonamide | Oral | National |
| 18 | Paracetamol | Analgesic | Oral, OTC | National |
| 20 | Ibuprofen + pseudoephedrine | NSAID | Oral, OTC | National |
| 22 | Codeine + paracetamol | Opioid | Oral | National |
| 23 | Oxycodone | Opioid | Oral | National |
| 26 | Fentanyl | Opioid | Transdermal patch | National |
| 29 | Sulfamethoxazole + trimethoprim | Sulfonamide | Oral | National |
| 32 | Furosemide | Sulfonamide | Oral, injection | National |
| 33 | Telmisartan + hydrochlorothiazide | Sulfonamide | Oral | EMA |
| 36 | Lidocaine + prilocaine | Local anaesthetic | Cream | National |
| 39 | Warfarin | Interaction partner | Oral | National |

This keeps every family, every route except eye drops, both EMA and national sources, six combination products and one interaction pair (warfarin with ibuprofen or acetylsalicylic acid).

## Known limits

- Authorisation route and brand availability were not verified per product.
- The cloud workspace cannot reach `www.ema.europa.eu` directly, so the spike needs to run on your machine or have that host allowed.
- Nothing here is clinical advice or a validated rule.

## Sources

- Romano A, et al. Towards a more precise diagnosis of hypersensitivity to beta-lactams, an EAACI position paper. Allergy 2020. From PubMed. https://doi.org/10.1111/all.14122
- Chaudhry SB, et al. Cephalosporins: a focus on side chains and beta-lactam cross-reactivity. Pharmacy 2019. https://pmc.ncbi.nlm.nih.gov/articles/PMC6789778/
- Kowalski ML, et al. Classification and practical approach to the diagnosis and management of hypersensitivity to nonsteroidal anti-inflammatory drugs. Allergy 2013. From PubMed. https://doi.org/10.1111/all.12260
- Doña I, et al. NSAIDs-hypersensitivity often induces a blended reaction pattern involving multiple organs. Scientific Reports 2018. https://pmc.ncbi.nlm.nih.gov/articles/PMC6232098
- Skov K, et al. Hypersensitivity to opioids: prevalence, mechanisms, diagnosis and management. Basic Clin Pharmacol Toxicol 2026. From PubMed, abstract only. https://doi.org/10.1111/bcpt.70182
- NHS Specialist Pharmacy Service. Choosing medicines in sulfonamide hypersensitivity. Updated 9 September 2026. https://sps.nhs.uk/articles/choosing-medicines-in-sulfonamide-hypersensitivity/
- BSACI. Allergy to local and general anaesthetics. https://www.bsaci.org/wp-content/uploads/2026/02/Allergy-to-Local-and-General-Anaesthetics.pdf
- Zhu LJ, et al. Road less traveled: drug hypersensitivity to fluoroquinolones, vancomycin, tetracyclines, and macrolides. Clin Rev Allergy Immunol 2022. From PubMed. Background for a possible later family. https://doi.org/10.1007/s12016-021-08919-5
- EMA. Download website data in JSON format. https://www.ema.europa.eu/en/about-us/about-website/download-website-data-json-data-format
- Example page supplied by YD, not usable as a rule source because it cites no references. https://www.timeofcare.com/opioid-allergies-and-cross-reactivity/
