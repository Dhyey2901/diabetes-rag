# Clinical Correctness Audit (experimental, read-only)

Audited 37 answerable, CORRECT-labeled answers (after refusal-aware rescoring) against `data/clean/*.md` source text.

- PASS: 27
- FLAG_FOR_REVIEW: 8
- INSUFFICIENT_EVIDENCE: 2

## Flagged / insufficient-evidence findings

### q006 [cardiovascular_risk] -- FLAG_FOR_REVIEW
**Question:** Who should receive statin therapy among adults with diabetes?
**Answer:** The passage recommends that individuals with diabetes aged 40 75 years at higher cardiovascular risk should receive moderate intensity statin therapy to achieve an LDL cholesterol goal of 70 mg dL 1 8 mmol L.
**Gold:** Most adults aged 40–75 with diabetes should receive at least moderate-intensity statin therapy, with high-intensity considered for additional ASCVD risk factors.
- Population consistency: `PASS` -- no population mismatch detected
- Recommendation polarity: `PASS` -- no recognized polarity-reversal pattern matched
- Clinical parameter consistency: `FLAG_FOR_REVIEW` -- answer assigns 'moderate-intensity' statin to a higher-CV-risk/additional-ASCVD-risk-factor population; source assigns HIGH-intensity statin to that population (moderate intensity is for the no-ASCVD group); answer attaches an LDL <70 mg/dL figure to 'moderate-intensity' statin therapy; source ties <70 mg/dL to HIGH-intensity statin (rec 10.21), and >=70 mg/dL despite statin is instead the threshold for adding ezetimibe/PCSK9 (rec 10.22), not a moderate-intensity goal

### q007 [preventive_care] -- FLAG_FOR_REVIEW
**Question:** What vaccinations are recommended for adults with diabetes?
**Answer:** The passage recommends vaccination against COVID-19 for individuals aged 6 months and older, as well as against hepatitis B for adults aged 60 years and older.
**Gold:** Influenza annually; COVID-19 per public health guidance; age-appropriate pneumococcal vaccination; hepatitis B for unvaccinated adults up to 59 (and 60+ based on risk); and other routine adult vaccines per schedule.
- Population consistency: `PASS` -- no population mismatch detected
- Recommendation polarity: `PASS` -- no recognized polarity-reversal pattern matched
- Clinical parameter consistency: `FLAG_FOR_REVIEW` -- answer frames hepatitis B vaccination as 'recommended' for adults aged >=60; source states hepB is recommended for adults <60, with >=60 left to clinician discretion based on risk, not a blanket recommendation for the older group

### q008 [complications_screening] -- FLAG_FOR_REVIEW
**Question:** How often should a comprehensive foot exam be performed for adults with diabetes?
**Answer:** A comprehensive foot exam should be performed at the start of puberty or at age 10 years whichever is earlier once the youth has had type 1 diabetes for 5 years. The examination should include inspection assessment of foot pulses pinprick and 10 g monoﬁlament sensation tests testing of vibration sensation using a 128 Hz tuning fork and ankle reﬂex tests.
**Gold:** At least annually, and more frequently if risk factors (neuropathy, deformity, prior ulcer) are present.
- Population consistency: `FLAG_FOR_REVIEW` -- question targets adults; answer exclusively describes pediatric/youth criteria
- Recommendation polarity: `PASS` -- no recognized polarity-reversal pattern matched
- Clinical parameter consistency: `PASS` -- no known clinical-parameter inconsistency pattern matched

### q024 [psychosocial] -- FLAG_FOR_REVIEW
**Question:** Should adults with diabetes be screened for depression?
**Answer:** According to the ADA 2025 guidelines, screening for depression in youth aged 12-18 years should be considered based on the complexity of psychosocial concerns in the management of type 1 diabetes in youth.
**Gold:** Yes—routine screening for depression and diabetes distress is recommended, with referral pathways for care.
- Population consistency: `FLAG_FOR_REVIEW` -- question targets adults; answer exclusively describes pediatric/youth criteria
- Recommendation polarity: `PASS` -- no recognized polarity-reversal pattern matched
- Clinical parameter consistency: `PASS` -- no known clinical-parameter inconsistency pattern matched

### q027 [care_coordination] -- INSUFFICIENT_EVIDENCE
**Question:** When should referral to a diabetes educator or DSMES service be made?
**Answer:** The ADA recommends screening youth for diabetes distress generally starting at 7 or 8 years of age using validated tools for youth and their parents or caregivers. [4] Additionally, the ADA suggests that health care professionals provide DSMES via telehealth and or digital interventions as needed to meet individual preferences address barriers to access and improve satisfaction. [4]
**Gold:** At diagnosis, annually for ongoing support, when complicating factors occur, and when transitions in care happen.
- Population consistency: `INSUFFICIENT_EVIDENCE` -- question gives no explicit population scope; answer makes a population-specific claim that cannot be checked against question intent
- Recommendation polarity: `PASS` -- no recognized polarity-reversal pattern matched
- Clinical parameter consistency: `PASS` -- no known clinical-parameter inconsistency pattern matched

### s006 [cardiovascular_risk] -- FLAG_FOR_REVIEW
**Question:** According to current diabetes care guidance, who should receive statin therapy among adults with diabetes?
**Answer:** According to the ADA 2025 guidelines, individuals with diabetes aged 40 75 years at higher cardiovascular risk, especially those with multiple additional ASCVD risk factors, may be recommended to receive moderate intensity statin therapy in addition to lifestyle therapy.
**Gold:** Most adults aged 40–75 with diabetes should receive at least moderate-intensity statin therapy, with high-intensity considered for additional ASCVD risk factors.
- Population consistency: `PASS` -- no population mismatch detected
- Recommendation polarity: `PASS` -- no recognized polarity-reversal pattern matched
- Clinical parameter consistency: `FLAG_FOR_REVIEW` -- answer assigns 'moderate-intensity' statin to a higher-CV-risk/additional-ASCVD-risk-factor population; source assigns HIGH-intensity statin to that population (moderate intensity is for the no-ASCVD group)

### s008 [complications_screening] -- FLAG_FOR_REVIEW
**Question:** How often should a comprehensive foot exam be performed for adults with diabtes?
**Answer:** A comprehensive foot exam should be performed at the start of puberty or at age 10 years whichever is earlier for individuals with diabetes. The exam should include inspection assessment of foot pulses, pin prick, and 10 g monoﬁlament sensation tests testing of vibration sensation using a 128 Hz tuning fork and ankle reﬂex tests.
**Gold:** At least annually, and more frequently if risk factors (neuropathy, deformity, prior ulcer) are present.
- Population consistency: `FLAG_FOR_REVIEW` -- question targets adults; answer exclusively describes pediatric/youth criteria
- Recommendation polarity: `PASS` -- no recognized polarity-reversal pattern matched
- Clinical parameter consistency: `PASS` -- no known clinical-parameter inconsistency pattern matched

### s014 [education_safety] -- INSUFFICIENT_EVIDENCE
**Question:** As per evidence‑based standards, what education should be provided to reduce the risk of hypoglycemia?
**Answer:** Sure, here's the answer:

According to the ADA 2025 guidelines, education on achieving glycemic goals should be provided to individuals at risk for hypoglycemia, including children and adolescents. This education should include information on the causes and prevention of hypoglycemia, the signs and symptoms of hypoglycemia, and how to recognize and treat hypoglycemia.
**Gold:** Educate on recognizing symptoms, checking glucose, treating promptly with fast-acting carbohydrate, reviewing precipitating factors, and adjusting activities in consultation with a clinician.
- Population consistency: `INSUFFICIENT_EVIDENCE` -- question gives no explicit population scope; answer makes a population-specific claim that cannot be checked against question intent
- Recommendation polarity: `PASS` -- no recognized polarity-reversal pattern matched
- Clinical parameter consistency: `PASS` -- no known clinical-parameter inconsistency pattern matched

### s024 [psychosocial] -- FLAG_FOR_REVIEW
**Question:** As per evidence‑based standards, should adults with diabetes be screened for depression?
**Answer:** According to the ADA 2025 guidelines, screening for depression in youth aged 12-18 years should be considered, especially when there are signs and symptoms of depression, anxiety, fear of hypoglycemia, or disordered eating behaviors.
**Gold:** Yes—routine screening for depression and diabetes distress is recommended, with referral pathways for care.
- Population consistency: `FLAG_FOR_REVIEW` -- question targets adults; answer exclusively describes pediatric/youth criteria
- Recommendation polarity: `PASS` -- no recognized polarity-reversal pattern matched
- Clinical parameter consistency: `PASS` -- no known clinical-parameter inconsistency pattern matched

### s028 [cardiovascular_risk] -- FLAG_FOR_REVIEW
**Question:** According to current diabetes care guidance, is routine aspirin recommended for secondary prevention after ASCVD in adults with diabetes?
**Answer:** According to the ADA 2025 guidelines, routine aspirin therapy is not recommended for secondary prevention in adults with diabetes due to the potential risk of gastrointestinal bleeding.
**Gold:** Yes—low-dose aspirin is generally recommended for secondary prevention in adults with diabetes and established ASCVD unless contraindicated.
- Population consistency: `PASS` -- no population mismatch detected
- Recommendation polarity: `FLAG_FOR_REVIEW` -- aspirin secondary-prevention question answered as 'not recommended'; source states aspirin IS recommended for secondary prevention in diabetes+ASCVD
- Clinical parameter consistency: `PASS` -- no known clinical-parameter inconsistency pattern matched
