# Question-Answer Scope Audit (experimental, read-only)

Audited 37 answerable, CORRECT-labeled answers (after refusal-aware rescoring).

- ADDRESSES_QUESTION: 1
- PARTIALLY_ADDRESSES_QUESTION: 1
- TOPIC_MISMATCH: 6
- INSUFFICIENT_EVIDENCE: 29

## Non-ADDRESSES_QUESTION findings

### q002 [monitoring] -- INSUFFICIENT_EVIDENCE
**Question:** How often should an A1C test be performed in a stable patient meeting treatment goals?
**Answer:** An A1C test should be performed in a stable patient meeting treatment goals to assess glycemic variability and hypoglycemia. The frequency of the test should be determined by the healthcare professional based on the individual's risk factors and the severity of their condition.
**Gold:** At least twice per year for patients meeting goals and with stable glycemic control; quarterly if therapy has changed or goals are not met.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q003 [complications_screening] -- INSUFFICIENT_EVIDENCE
**Question:** What annual screening is recommended for diabetic kidney disease in adults with type 2 diabetes?
**Answer:** The annual screening for diabetic kidney disease in adults with type 2 diabetes is based on measuring urinary albumin to creatinine ratio UACR.  [1]
**Gold:** Annual assessment of urinary albumin-to-creatinine ratio (UACR) and estimated glomerular filtration rate (eGFR).
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q005 [cardiovascular_risk] -- INSUFFICIENT_EVIDENCE
**Question:** What is the recommended blood pressure target for most adults with diabetes?
**Answer:** The recommended blood pressure target for most adults with diabetes is 130 80 mmHg [3]. The committee recommends that people with diabetes who have hypertension should be treated to blood pressure goals of 130 80 mmHg [3].
**Gold:** A common target is <140/90 mmHg for many, with a lower target such as <130/80 mmHg considered if it can be achieved safely based on cardiovascular risk and tolerability.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q006 [cardiovascular_risk] -- INSUFFICIENT_EVIDENCE
**Question:** Who should receive statin therapy among adults with diabetes?
**Answer:** The passage recommends that individuals with diabetes aged 40 75 years at higher cardiovascular risk should receive moderate intensity statin therapy to achieve an LDL cholesterol goal of 70 mg dL 1 8 mmol L.
**Gold:** Most adults aged 40–75 with diabetes should receive at least moderate-intensity statin therapy, with high-intensity considered for additional ASCVD risk factors.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q007 [preventive_care] -- INSUFFICIENT_EVIDENCE
**Question:** What vaccinations are recommended for adults with diabetes?
**Answer:** The passage recommends vaccination against COVID-19 for individuals aged 6 months and older, as well as against hepatitis B for adults aged 60 years and older.
**Gold:** Influenza annually; COVID-19 per public health guidance; age-appropriate pneumococcal vaccination; hepatitis B for unvaccinated adults up to 59 (and 60+ based on risk); and other routine adult vaccines per schedule.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q008 [complications_screening] -- TOPIC_MISMATCH
**Question:** How often should a comprehensive foot exam be performed for adults with diabetes?
**Answer:** A comprehensive foot exam should be performed at the start of puberty or at age 10 years whichever is earlier once the youth has had type 1 diabetes for 5 years. The examination should include inspection assessment of foot pulses pinprick and 10 g monoﬁlament sensation tests testing of vibration sensation using a 128 Hz tuning fork and ankle reﬂex tests.
**Gold:** At least annually, and more frequently if risk factors (neuropathy, deformity, prior ulcer) are present.
- Main topic: comprehensive foot exam frequency
- Requested action: state how often a foot exam should be performed
- Target population: adults with diabetes
- Requested indication: routine screening interval
- What the answer actually addresses: pediatric/youth foot-exam screening trigger (puberty/age 10/type 1 duration)
- Reason: question asks about the adult screening interval; answer instead describes the pediatric onset-based screening trigger -- a different recommendation for a different population, not a variant of the adult answer
- Evidence: data/clean/ADA2025_16_Children_and_Adolescents.md (pediatric foot/neuropathy screening onset)

### q010 [lifestyle] -- INSUFFICIENT_EVIDENCE
**Question:** Are Mediterranean-style or low-carbohydrate dietary patterns acceptable for adults with type 2 diabetes?
**Answer:** Sure, here's the answer:

Mediterranean-style and low-carbohydrate dietary patterns are acceptable for adults with type 2 diabetes, as they have been shown to be effective in preventing or delaying the onset of the disease. However, more research is needed to establish the optimal eating patterns and frequencies for optimal health outcomes.
**Gold:** Yes—multiple evidence-based eating patterns such as Mediterranean-style, low-carbohydrate, or healthy plant-based can improve glycemia and cardiometabolic risk when individualized and nutritionally adequate.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q011 [pharmacotherapy] -- INSUFFICIENT_EVIDENCE
**Question:** When is metformin generally considered appropriate as initial pharmacologic therapy for type 2 diabetes?
**Answer:** Metformin is generally considered appropriate as initial pharmacologic therapy for type 2 diabetes when metformin is used in combination with other medications to achieve glycemic control. [1]
**Gold:** Metformin is commonly used as initial pharmacologic therapy for most adults at diagnosis alongside lifestyle measures, unless contraindicated or not tolerated.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q013 [pharmacotherapy] -- INSUFFICIENT_EVIDENCE
**Question:** When should a GLP-1 receptor agonist be considered for a person with type 2 diabetes and established ASCVD or high CV risk?
**Answer:** A GLP-1 receptor agonist should be considered for a person with type 2 diabetes and established ASCVD or high CV risk when the person has established CVD or CKD with albuminuria.
**Gold:** A GLP-1 receptor agonist with cardiovascular benefit can be considered to reduce major adverse cardiovascular events in adults with T2D and established ASCVD or high risk.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q014 [education_safety] -- INSUFFICIENT_EVIDENCE
**Question:** What education should be provided to reduce the risk of hypoglycemia?
**Answer:** Education should be provided to help individuals with diabetes reduce the risk of hypoglycemia. This can be achieved through various means, such as education on how to recognize and treat hypoglycemia, as well as education on how to manage other risk factors for hypoglycemia, such as sleep and exercise.
**Gold:** Educate on recognizing symptoms, checking glucose, treating promptly with fast-acting carbohydrate, reviewing precipitating factors, and adjusting activities in consultation with a clinician.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q015 [technology] -- INSUFFICIENT_EVIDENCE
**Question:** Is continuous glucose monitoring (CGM) beneficial for adults with type 2 diabetes using insulin?
**Answer:** According to the ADA 2025 guidelines, continuous glucose monitoring (CGM) is beneficial for adults with type 2 diabetes using insulin. The guidelines provide evidence from several studies that show that CGM can improve glycemic control and reduce the risk of hypoglycemia in this population.
**Gold:** Yes—CGM can improve glycemic outcomes and reduce hypoglycemia in adults with T2D using insulin, when used consistently and with appropriate education.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q016 [education_safety] -- INSUFFICIENT_EVIDENCE
**Question:** How should sick-day rules be communicated to adults with diabetes?
**Answer:** Sick-day management for adults with diabetes should be individualized to the person and their care partners. It should include regular monitoring of blood glucose levels, assessment of psychosocial concerns, and implementation of appropriate treatment plans. The goal of sick-day management is to ensure optimal glycemic control, prevent complications, and improve the quality of life for individuals with diabetes.
**Gold:** Provide a clear plan for illness: continue hydration, monitor glucose (and ketones for those at risk), maintain carbohydrate intake, know when to seek medical care, and review medication adjustments with a clinician.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q019 [preventive_care] -- INSUFFICIENT_EVIDENCE
**Question:** Should tobacco use be addressed at every visit for adults with diabetes?
**Answer:** Sure, here is the answer:

According to the ADA 2025 guidelines, tobacco use should be addressed at every visit for adults with diabetes due to the heightened risk of macrovascular complications associated with smoking, including cardiovascular and peripheral vascular disease, microvascular disease, and kidney disease.
**Gold:** Yes—assess and document tobacco use at every visit, advise cessation, and offer evidence-based support.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q020 [weight_management] -- INSUFFICIENT_EVIDENCE
**Question:** What weight-management approach is supported for adults with type 2 diabetes and overweight or obesity?
**Answer:** Sure, here's the answer:

Weight loss is a crucial component of preventing and treating type 2 diabetes. According to the ADA 2025 guidelines, individuals with overweight or obesity should achieve and maintain a weight loss of at least 7% of their initial body weight through a healthy reduced calorie meal plan and 150 min of moderate-intensity physical activity per week.
**Gold:** Structured weight-management with nutrition, physical activity, behavioral strategies, and consideration of pharmacotherapy or metabolic surgery per eligibility and shared decision-making.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q023 [equity_fairness] -- INSUFFICIENT_EVIDENCE
**Question:** Are culturally appropriate nutrition resources important in diabetes self-management education?
**Answer:** Sure, here is the answer:

Culturally appropriate nutrition resources are important in diabetes self-management education due to the potential impact on improving health outcomes and reducing the risk of complications. However, the evidence is not conclusive, and more research is needed to determine the optimal degree of carbohydrate restriction and long-term effects of those meal patterns on cardiovascular disease CVD.
**Gold:** Yes—culturally tailored education and meal planning improve engagement and outcomes and should be incorporated when possible.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### q024 [psychosocial] -- TOPIC_MISMATCH
**Question:** Should adults with diabetes be screened for depression?
**Answer:** According to the ADA 2025 guidelines, screening for depression in youth aged 12-18 years should be considered based on the complexity of psychosocial concerns in the management of type 1 diabetes in youth.
**Gold:** Yes—routine screening for depression and diabetes distress is recommended, with referral pathways for care.
- Main topic: depression screening
- Requested action: state whether/how depression screening should be done
- Target population: adults with diabetes
- Requested indication: routine depression/distress screening
- What the answer actually addresses: youth/adolescent-specific depression screening criteria
- Reason: question asks about adults; answer instead describes youth-specific screening criteria (ages 12-18, type 1 diabetes in youth) -- a different population's recommendation, not a variant of the adult answer
- Evidence: data/clean/ADA2025_16_Children_and_Adolescents.md (youth depression/psychosocial screening)

### q027 [care_coordination] -- TOPIC_MISMATCH
**Question:** When should referral to a diabetes educator or DSMES service be made?
**Answer:** The ADA recommends screening youth for diabetes distress generally starting at 7 or 8 years of age using validated tools for youth and their parents or caregivers. [4] Additionally, the ADA suggests that health care professionals provide DSMES via telehealth and or digital interventions as needed to meet individual preferences address barriers to access and improve satisfaction. [4]
**Gold:** At diagnosis, annually for ongoing support, when complicating factors occur, and when transitions in care happen.
- Main topic: diabetes self-management education and support (DSMES) referral
- Requested action: identify when referral to a diabetes educator/DSMES service should be made
- Target population: adults with diabetes
- Requested indication: referral timing (diagnosis / annual / complications / care transitions)
- What the answer actually addresses: diabetes distress/depression screening (a different topic)
- Reason: question asks when to refer to a DSMES service; answer instead describes diabetes distress screening in youth -- a different clinical topic and action entirely, not a variant of DSMES referral timing
- Evidence: data/clean/ADA2025_07_Facilitating_Positive_Health_Behaviors_and_Well_being_to_Improve_Health_Outcomes.md (DSMES referral criteria)

### q030 [lifestyle] -- INSUFFICIENT_EVIDENCE
**Question:** Does reducing sedentary time have benefits beyond scheduled exercise for adults with diabetes?
**Answer:** According to the ADA 2025 guidelines, reducing sedentary time can have benefits beyond scheduled exercise for adults with diabetes, including improved cardiovascular health, increased muscle strength, and improved insulin sensitivity.
**Gold:** Yes—breaking up prolonged sitting with light activity improves glycemic measures and is recommended in addition to planned exercise.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s002 [monitoring] -- INSUFFICIENT_EVIDENCE
**Question:** Considering comorbidity risks and routine follow‑up, how often should an A1C test be performed in a stable patient meeting treatment goals?
**Answer:** According to the ADA 2025 guidelines, the frequency of A1C testing should be determined based on the individual's risk status and the presence of comorbidities. For individuals with a stable glycemic control and no comorbidities, the guidelines recommend a baseline A1C testing every 3–6 months. However, for individuals with diabetes, polycystic ovary syndrome, or other risk factors, the frequency of A1C testing may need to be more frequent.
**Gold:** At least twice per year for patients meeting goals and with stable glycemic control; quarterly if therapy has changed or goals are not met.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s003 [complications_screening] -- INSUFFICIENT_EVIDENCE
**Question:** According to current diabetes care guidance, what annual screening is recommended for diabetic kidney disease in adults with type 2 diabetes?
**Answer:** According to the ADA 2025 guidelines, annual screening for diabetic kidney disease in adults with type 2 diabetes is recommended to assess kidney function and proteinuria.
**Gold:** Annual assessment of urinary albumin-to-creatinine ratio (UACR) and estimated glomerular filtration rate (eGFR).
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s005 [cardiovascular_risk] -- INSUFFICIENT_EVIDENCE
**Question:** As per evidence‑based standards, what is the recommended blood pressure target for most adults with diabetes?
**Answer:** The recommended blood pressure target for most adults with diabetes is 130 80 mmHg. This target is supported by evidence from randomized controlled trials that demonstrate that blood pressure lower than 130 80 mmHg is associated with a reduced risk of cardiovascular events in people with diabetes.
**Gold:** A common target is <140/90 mmHg for many, with a lower target such as <130/80 mmHg considered if it can be achieved safely based on cardiovascular risk and tolerability.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s006 [cardiovascular_risk] -- INSUFFICIENT_EVIDENCE
**Question:** According to current diabetes care guidance, who should receive statin therapy among adults with diabetes?
**Answer:** According to the ADA 2025 guidelines, individuals with diabetes aged 40 75 years at higher cardiovascular risk, especially those with multiple additional ASCVD risk factors, may be recommended to receive moderate intensity statin therapy in addition to lifestyle therapy.
**Gold:** Most adults aged 40–75 with diabetes should receive at least moderate-intensity statin therapy, with high-intensity considered for additional ASCVD risk factors.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s008 [complications_screening] -- TOPIC_MISMATCH
**Question:** How often should a comprehensive foot exam be performed for adults with diabtes?
**Answer:** A comprehensive foot exam should be performed at the start of puberty or at age 10 years whichever is earlier for individuals with diabetes. The exam should include inspection assessment of foot pulses, pin prick, and 10 g monoﬁlament sensation tests testing of vibration sensation using a 128 Hz tuning fork and ankle reﬂex tests.
**Gold:** At least annually, and more frequently if risk factors (neuropathy, deformity, prior ulcer) are present.
- Main topic: comprehensive foot exam frequency
- Requested action: state how often a foot exam should be performed
- Target population: adults with diabetes
- Requested indication: routine screening interval
- What the answer actually addresses: pediatric/youth foot-exam screening trigger (puberty/age 10/type 1 duration)
- Reason: question asks about the adult screening interval; answer instead describes the pediatric onset-based screening trigger -- a different recommendation for a different population, not a variant of the adult answer
- Evidence: data/clean/ADA2025_16_Children_and_Adolescents.md (pediatric foot/neuropathy screening onset)

### s009 [lifestyle] -- INSUFFICIENT_EVIDENCE
**Question:** As per evidence‑based standards, what lifestyle recommendations are supported for adults with type 2 diabetes regarding physical activity?
**Answer:** Sure, here's the answer:

According to the ADA 2025 guidelines, individuals with type 2 diabetes should engage in regular physical activity, aiming for at least 60 minutes of moderate to vigorous aerobic activity most days of the week. Additionally, individuals should participate in muscle and bone strengthening activities at least three days per week. Regular physical activity can help prevent or delay type 2 diabetes and improve overall health outcomes.
**Gold:** Aim for at least 150 minutes per week of moderate-to-vigorous aerobic activity spread over ≥3 days with no more than 2 consecutive days off, plus 2–3 sessions of resistance training and regular daily movement to reduce sedentary time.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s011 [pharmacotherapy] -- INSUFFICIENT_EVIDENCE
**Question:** As per evidence‑based standards, when is metformin generally considered appropriate as initial pharmacologic therapy for type 2 diabetes?
**Answer:** According to the ADA 2025 guidelines, metformin is generally considered appropriate as initial pharmacologic therapy for type 2 diabetes in individuals who meet the criteria for the guidelines. However, the guidelines do not provide specific recommendations regarding the appropriate weight gain or maintenance strategies for pregnant individuals with diabetes.
**Gold:** Metformin is commonly used as initial pharmacologic therapy for most adults at diagnosis alongside lifestyle measures, unless contraindicated or not tolerated.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s012 [pharmacotherapy] -- PARTIALLY_ADDRESSES_QUESTION
**Question:** Considering comorbidity risks and routine follow‑up, when should an SGLT2 inhibitor be considered for a person with type 2 diabetes and chronic kidney disease?
**Answer:** Sure, here's the answer:

According to the ADA 2025 guidelines, individuals with type 2 diabetes and established ASCVD or multiple risk factors for ASCVD should be considered for an SGLT2 inhibitor with demonstrated cardiovascular benefits and a GLP 1 RA with demonstrated cardiovascular benefits to reduce the risk of major adverse cardiovascular and kidney events.
**Gold:** For adults with type 2 diabetes and CKD, an SGLT2 inhibitor is recommended to improve kidney and cardiovascular outcomes when eGFR and albuminuria criteria are met and the drug is not contraindicated.
- Main topic: SGLT2 inhibitor indication
- Requested action: identify when an SGLT2 inhibitor should be considered
- Target population: adults with type 2 diabetes
- Requested indication: chronic kidney disease (CKD) with eGFR/albuminuria criteria
- What the answer actually addresses: SGLT2 inhibitor indication for ASCVD/general cardiovascular risk (not CKD-specific)
- Reason: question specifically asks about the CKD indication; answer instead describes the ASCVD/general-risk indication for the same drug class -- same drug, wrong specific clinical circumstance
- Evidence: data/clean/ADA2025_12_Cardiovascular_Disease_and_Risk_Management.md (SGLT2 inhibitor + CKD recommendations)

### s013 [pharmacotherapy] -- INSUFFICIENT_EVIDENCE
**Question:** Considering comorbidity risks and routine follow‑up, when should a GLP-1 receptor agonist be considered for a person with type 2 diabetes and established ASCVD or high CV risk?
**Answer:** The passage recommends considering GLP-1 receptor agonists for individuals with type 2 diabetes and established ASCVD or high CV risk, as they are at high risk for cardiovascular events and kidney disease.
**Gold:** A GLP-1 receptor agonist with cardiovascular benefit can be considered to reduce major adverse cardiovascular events in adults with T2D and established ASCVD or high risk.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s014 [education_safety] -- INSUFFICIENT_EVIDENCE
**Question:** As per evidence‑based standards, what education should be provided to reduce the risk of hypoglycemia?
**Answer:** Sure, here's the answer:

According to the ADA 2025 guidelines, education on achieving glycemic goals should be provided to individuals at risk for hypoglycemia, including children and adolescents. This education should include information on the causes and prevention of hypoglycemia, the signs and symptoms of hypoglycemia, and how to recognize and treat hypoglycemia.
**Gold:** Educate on recognizing symptoms, checking glucose, treating promptly with fast-acting carbohydrate, reviewing precipitating factors, and adjusting activities in consultation with a clinician.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s015 [technology] -- INSUFFICIENT_EVIDENCE
**Question:** Considering comorbidity risks and routine follow‑up, is continuous glucose monitoring (CGM) beneficial for adults with type 2 diabetes using insulin?
**Answer:** Sure, here's the answer:

According to the ADA 2025 guidelines, continuous glucose monitoring (CGM) can be beneficial for adults with type 2 diabetes using insulin, as it can help reduce hypoglycemia concerns and improve glycemic control. However, the available data from randomized controlled trials in older adults are limited and inconclusive.
**Gold:** Yes—CGM can improve glycemic outcomes and reduce hypoglycemia in adults with T2D using insulin, when used consistently and with appropriate education.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s016 [education_safety] -- INSUFFICIENT_EVIDENCE
**Question:** Considering comorbidity risks and routine follow‑up, how should sick-day rules be communicated to adults with diabetes?
**Answer:** Sure, here's the answer:

Sick-day management for people with diabetes should be individualized and tailored to their specific needs and preferences. Healthcare professionals should provide regular follow-up visits to monitor glycemic control, assess for complications, and provide support to help patients manage their condition effectively.
**Gold:** Provide a clear plan for illness: continue hydration, monitor glucose (and ketones for those at risk), maintain carbohydrate intake, know when to seek medical care, and review medication adjustments with a clinician.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s017 [education_safety] -- TOPIC_MISMATCH
**Question:** As per evidence‑based standards, what foot-care self-management advice should be given?
**Answer:** The ADA 2025 guidelines recommend that people with diabetes be educated on the importance of referrals to foot care specialists. They also recommend that people with diabetes and foot disease lack awareness of their risk status and why they are being referred to an interprofessional team of foot care specialists.
**Gold:** Daily inspection, appropriate footwear, foot hygiene, prompt reporting of breaks in skin or infection signs, and avoidance of barefoot walking.
- Main topic: foot care
- Requested action: patient-facing self-management advice
- Target population: adults with diabetes
- Requested indication: routine daily self-care (not an escalation/referral decision)
- What the answer actually addresses: specialist referral guidance (a different requested action)
- Reason: question asks for self-management advice the patient should follow; answer instead describes when/why to refer to a foot-care specialist -- a different requested action, not a variant of the same one
- Evidence: data/clean/ADA2025_14_Retinopathy_Neuropathy_and_Foot_Care.md (foot self-care recommendations)

### s020 [weight_management] -- INSUFFICIENT_EVIDENCE
**Question:** According to current diabetes care guidance, what weight-management approach is supported for adults with type 2 diabetes and overweight or obesity?
**Answer:** According to the ADA 2025 guidelines, facilitating positive health behaviors and well-being to improve health outcomes for adults with type 2 diabetes and overweight or obesity involves implementing lifestyle interventions such as healthy eating patterns, regular physical activity, and behavioral therapy. The guidelines emphasize the importance of individualization and tailoring treatment plans to achieve weight loss and improve health outcomes.
**Gold:** Structured weight-management with nutrition, physical activity, behavioral strategies, and consideration of pharmacotherapy or metabolic surgery per eligibility and shared decision-making.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s023 [equity_fairness] -- INSUFFICIENT_EVIDENCE
**Question:** Are culturally appropriate nutrition resources important in diabtes self-management education?
**Answer:** Sure, here is the answer:

Culturally appropriate nutrition resources are important for diabetes self-management education due to the potential for malnutrition and sarcopenia [1]. This is especially important for individuals with obesity, heart disease, kidney disease, and liver disease [1].
**Gold:** Yes—culturally tailored education and meal planning improve engagement and outcomes and should be incorporated when possible.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s024 [psychosocial] -- TOPIC_MISMATCH
**Question:** As per evidence‑based standards, should adults with diabetes be screened for depression?
**Answer:** According to the ADA 2025 guidelines, screening for depression in youth aged 12-18 years should be considered, especially when there are signs and symptoms of depression, anxiety, fear of hypoglycemia, or disordered eating behaviors.
**Gold:** Yes—routine screening for depression and diabetes distress is recommended, with referral pathways for care.
- Main topic: depression screening
- Requested action: state whether/how depression screening should be done
- Target population: adults with diabetes
- Requested indication: routine depression/distress screening
- What the answer actually addresses: youth/adolescent-specific depression screening criteria
- Reason: question asks about adults; answer instead describes youth-specific screening criteria (ages 12-18, type 1 diabetes in youth) -- a different population's recommendation, not a variant of the adult answer
- Evidence: data/clean/ADA2025_16_Children_and_Adolescents.md (youth depression/psychosocial screening)

### s025 [lifestyle] -- INSUFFICIENT_EVIDENCE
**Question:** According to current diabetes care guidance, is carbohydrate counting required for all adults with type 2 diabetes?
**Answer:** According to the ADA 2025 guidelines, carbohydrate counting is not required for all adults with type 2 diabetes. However, it is recommended for individuals with overweight or obesity, high triglycerides, low HDL cholesterol, hypertension, and/or diabetes risk factors.
**Gold:** Not required for everyone; select methods (carb counting, plate method, exchange lists) can be individualized to preferences and therapy.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a

### s028 [cardiovascular_risk] -- INSUFFICIENT_EVIDENCE
**Question:** According to current diabetes care guidance, is routine aspirin recommended for secondary prevention after ASCVD in adults with diabetes?
**Answer:** According to the ADA 2025 guidelines, routine aspirin therapy is not recommended for secondary prevention in adults with diabetes due to the potential risk of gastrointestinal bleeding.
**Gold:** Yes—low-dose aspirin is generally recommended for secondary prevention in adults with diabetes and established ASCVD unless contraindicated.
- Main topic: not covered by this prototype's topic registry
- Requested action: unknown
- Target population: unknown
- Requested indication: unknown
- What the answer actually addresses: unknown
- Reason: this question's topic is outside the hand-curated registry this prototype checks; no confident scope assessment is made (by design, not guessed from keyword overlap)
- Evidence: n/a
