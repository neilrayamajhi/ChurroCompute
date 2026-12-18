**60 environments.** 23 could be checked; 1 of those has a broken grader.

| Result | Environments |
|---|---|
| Broken grader | 1 |
| Written for another verifiers version | 3 |
| Couldn't be checked | 34 |
| Grades correctly, but rejects reworded correct answers | 4 |
| Grades correctly | 18 |

### Broken grader (1)

- `liuliu/regex-craft`: a wrong answer scores 0.5, as much as the correct answer (0.5)

### Written for another verifiers version (3)

- `amitprakash2005/sad`: built for a verifiers older than 0.3; not checked
- `joeljose/iso8601-recurrence`: the grader only reads dict-shaped messages, so it was likely written for another verifiers version (a version mismatch, not a grading bug)
- `medarc/mmlu-pro-health`: built for a verifiers older than 0.3; not checked

### Couldn't be checked (34)

- `arcee-ai/ifeval`: the answer key scores 0 in every format; it may not be a literal answer
- `charliethompson/commonground-elicit`: the environment failed to load
- `charliethompson/commonground-predict`: the environment failed to load
- `dev-team/gsm8k`: the answer key scores 0 in every format; it may not be a literal answer
- `ergotts/socratic-method`: the answer key scores 0 in every format; it may not be a literal answer
- `halfounce/exact-determinant`: the answer key scores 0 in every format; it may not be a literal answer
- `intertwine/sv-env-network-logs`: the check took longer than the time limit
- `johannes/intellect-math`: the answer key scores 0 in every format; it may not be a literal answer
- `kuberdenis/context-select`: the answer key scores 0 in every format; it may not be a literal answer
- `kunumi/GoodSirMath8k`: the check took longer than the time limit
- `kyleavery/capa`: the check took longer than the time limit
- `kyleavery/cybersoceval`: the answer key scores 0 in every format; it may not be a literal answer
- `ljt019/rust-cargo`: no reference answer or solution to test with
- `m8ngotree/hendrycksmath`: the answer key scores 0 in every format; it may not be a literal answer
- `maziyar/OpenMed_PII_Detection`: the answer key scores 0 in every format; it may not be a literal answer
- `medarc/head-qa-v2`: the environment failed to load
- `nguyen599/backend-bench`: the environment package failed to install
- `ob1/blind-cartographer`: the environment failed to load
- `petern/mastermind`: no reference answer or solution to test with
- `popfido/misguided_attention`: the environment failed to load
- `primeintellect/acereason-math`: the answer key scores 0 in every format; it may not be a literal answer
- `primeintellect/deepscaler-math`: the answer key scores 0 in every format; it may not be a literal answer
- `primeintellect/legalbench`: the environment failed to load
- `primeintellect/pydantic-adherence`: no reference answer or solution to test with
- `primeintellect/science-env`: the environment failed to load
- `primeintellect/skywork-math`: the answer key scores 0 in every format; it may not be a literal answer
- `sami/countdown`: the answer key scores 0 in every format; it may not be a literal answer
- `siddharth899/clrs-algorithms`: the environment failed to load
- `srthkdev/contract_nli_env`: the answer key scores 0 in every format; it may not be a literal answer
- `tonic/deepconf`: the environment failed to load
- `tylergolato/geroprotector-ranking`: the environment failed to load
- `walln/graphwalks`: the answer key scores 0 in every format; it may not be a literal answer
- `wambosec/mnist-adversarial`: the check took longer than the time limit
- `wondering-camel/thematic-generalization`: the environment failed to load

### Grades correctly, but rejects reworded correct answers (4)

- `ibra-niang/low-resource-translation`: strict about format: rejects 100% of correct answers worded differently (e.g. 'Answer: X')
- `kunumi/mbti`: strict about format: rejects 60% of correct answers worded differently (e.g. 'Answer: X')
- `primeintellect/lisanbench`: strict about format: rejects 60% of correct answers worded differently (e.g. 'Answer: X')
- `sgzsh269/fingpt-sentiment`: strict about format: rejects 100% of correct answers worded differently (e.g. 'Answer: X')

### Grades correctly (18)

- `henriquegodoy/extract-zero`
- `maziyar/OpenMed_ADE`
- `maziyar/OpenMed_BioASQ`
- `maziyar/OpenMed_DDI`
- `maziyar/OpenMed_DDXPlus`
- `maziyar/OpenMed_HealthFact`
- `maziyar/OpenMed_ICD10`
- `maziyar/OpenMed_MedDialog`
- `maziyar/OpenMed_MedMCQA`
- `maziyar/OpenMed_MedXpertQA`
- `maziyar/OpenMed_RadQA`
- `primeintellect/ascii-tree`
- `primeintellect/reverse-text`
- `rose/arc-agi`
- `runes/temporal-bench`
- `shashwat23/ifbench`: doing nothing earns 0.325 (the correct answer earns 0.34); check this is intended
- `srthkdev/legalbench`
- `will/gsm8k`

