# Churro scoreboard

Checked 2026-10-23. 60 environments: 1 broken, 0 partly broken, 22 ok, 37 can't check.

| Environment | Status | Tasks checked | Broken | Notes |
| --- | --- | --- | --- | --- |
| liuliu/regex-craft | broken | 5 | 5 | a wrong answer scores 0.5, as much as the correct answer (0.5); rejects 20% of reworded correct answers |
| henriquegodoy/extract-zero | ok | 1 | 0 |  |
| ibra-niang/low-resource-translation | ok | 5 | 0 | strict about format: rejects 100% of correct answers worded differently (e.g. 'Answer: X') |
| kunumi/mbti | ok | 5 | 0 | strict about format: rejects 60% of correct answers worded differently (e.g. 'Answer: X') |
| maziyar/OpenMed_ADE | ok | 5 | 0 |  |
| maziyar/OpenMed_BioASQ | ok | 5 | 0 |  |
| maziyar/OpenMed_DDI | ok | 5 | 0 |  |
| maziyar/OpenMed_DDXPlus | ok | 5 | 0 |  |
| maziyar/OpenMed_HealthFact | ok | 5 | 0 |  |
| maziyar/OpenMed_ICD10 | ok | 5 | 0 |  |
| maziyar/OpenMed_MedDialog | ok | 5 | 0 | rejects 20% of reworded correct answers |
| maziyar/OpenMed_MedMCQA | ok | 5 | 0 |  |
| maziyar/OpenMed_MedXpertQA | ok | 5 | 0 |  |
| maziyar/OpenMed_RadQA | ok | 5 | 0 |  |
| primeintellect/ascii-tree | ok | 5 | 0 |  |
| primeintellect/lisanbench | ok | 5 | 0 | strict about format: rejects 60% of correct answers worded differently (e.g. 'Answer: X') |
| primeintellect/reverse-text | ok | 5 | 0 |  |
| rose/arc-agi | ok | 5 | 0 |  |
| runes/temporal-bench | ok | 5 | 0 |  |
| sgzsh269/fingpt-sentiment | ok | 5 | 0 | strict about format: rejects 100% of correct answers worded differently (e.g. 'Answer: X') |
| shashwat23/ifbench | ok | 5 | 0 | doing nothing earns 0.325 (the correct answer earns 0.34); check this is intended |
| srthkdev/legalbench | ok | 1 | 0 |  |
| will/gsm8k | ok | 5 | 0 |  |
| amitprakash2005/sad | can't check | 0 | 0 | built for a verifiers older than 0.3; not checked |
| arcee-ai/ifeval | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| charliethompson/commonground-elicit | can't check | 0 | 0 | the environment failed to load |
| charliethompson/commonground-predict | can't check | 0 | 0 | the environment failed to load |
| dev-team/gsm8k | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| ergotts/socratic-method | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| halfounce/exact-determinant | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| intertwine/sv-env-network-logs | can't check | 0 | 0 | the check took longer than the time limit |
| joeljose/iso8601-recurrence | can't check | 0 | 0 | the grader only reads dict-shaped messages, so it was likely written for another verifiers version (a version mismatch, not a grading bug) |
| johannes/intellect-math | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| kuberdenis/context-select | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| kunumi/GoodSirMath8k | can't check | 0 | 0 | the check took longer than the time limit |
| kyleavery/capa | can't check | 0 | 0 | the check took longer than the time limit |
| kyleavery/cybersoceval | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| ljt019/rust-cargo | can't check | 0 | 0 | no reference answer or solution to test with |
| m8ngotree/hendrycksmath | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| maziyar/OpenMed_PII_Detection | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| medarc/head-qa-v2 | can't check | 0 | 0 | the environment failed to load |
| medarc/mmlu-pro-health | can't check | 0 | 0 | built for a verifiers older than 0.3; not checked |
| nguyen599/backend-bench | can't check | 0 | 0 | the environment package failed to install |
| ob1/blind-cartographer | can't check | 0 | 0 | the environment failed to load |
| petern/mastermind | can't check | 0 | 0 | no reference answer or solution to test with |
| popfido/misguided_attention | can't check | 0 | 0 | the environment failed to load |
| primeintellect/acereason-math | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| primeintellect/deepscaler-math | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| primeintellect/legalbench | can't check | 0 | 0 | the environment failed to load |
| primeintellect/pydantic-adherence | can't check | 0 | 0 | no reference answer or solution to test with |
| primeintellect/science-env | can't check | 0 | 0 | the environment failed to load |
| primeintellect/skywork-math | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| sami/countdown | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| siddharth899/clrs-algorithms | can't check | 0 | 0 | the environment failed to load |
| srthkdev/contract_nli_env | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| tonic/deepconf | can't check | 0 | 0 | the environment failed to load |
| tylergolato/geroprotector-ranking | can't check | 0 | 0 | the environment failed to load |
| walln/graphwalks | can't check | 0 | 0 | the answer key scores 0 in every format; it may not be a literal answer |
| wambosec/mnist-adversarial | can't check | 0 | 0 | the check took longer than the time limit |
| wondering-camel/thematic-generalization | can't check | 0 | 0 | the environment failed to load |
