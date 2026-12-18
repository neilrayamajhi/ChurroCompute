**60 environments.** 30 could be checked; 2 of those have a broken grader.

| Result | Environments |
|---|---|
| Broken grader | 2 |
| Written for another verifiers version | 3 |
| Couldn't be checked | 27 |
| Grades correctly, but rejects reworded correct answers | 7 |
| Grades correctly | 21 |

### Broken grader (2)

- `liuliu/regex-craft`: a wrong answer scores 0.5, as much as the correct answer (0.5)
- `maziyar/OpenMed_ICD10`: a wrong answer scores 0.05, as much as the correct answer (0.05)

### Written for another verifiers version (3)

- `amitprakash2005/sad`: built for a verifiers older than 0.3; not checked
- `joeljose/iso8601-recurrence`: the grader only reads dict-shaped messages, so it was likely written for another verifiers version (a version mismatch, not a grading bug)
- `medarc/mmlu-pro-health`: built for a verifiers older than 0.3; not checked

### Couldn't be checked (27)

- `arcee-ai/ifeval`: the answer key scores 0 in every format; it may not be a literal answer
- `ergotts/socratic-method`: the answer key scores 0 in every format; it may not be a literal answer
- `halfounce/exact-determinant`: the answer key scores 0 in every format; it may not be a literal answer
- `intertwine/sv-env-network-logs`: the check took longer than the time limit
- `johannes/intellect-math`: its grader can't run on Windows (process pool); recheck on Linux
- `kuberdenis/activity-summary`: the answer key scores 0 in every format; it may not be a literal answer
- `kuberdenis/context-select`: the answer key scores 0 in every format; it may not be a literal answer
- `kyleavery/cybersoceval`: the answer key scores 0 in every format; it may not be a literal answer
- `ljt019/rust-cargo`: no reference answer or solution to test with
- `m8ngotree/hendrycksmath`: its grader can't run on Windows (process pool); recheck on Linux
- `maziyar/OpenMed_PII_Detection`: the answer key scores 0 in every format; it may not be a literal answer
- `medarc/head-qa-v2`: the environment failed to load
- `nguyen599/backend-bench`: the environment package failed to install
- `ob1/blind-cartographer`: the environment failed to load
- `popfido/misguided_attention`: the environment failed to load
- `primeintellect/acereason-math`: its grader can't run on Windows (process pool); recheck on Linux
- `primeintellect/deepscaler-math`: its grader can't run on Windows (process pool); recheck on Linux
- `primeintellect/legalbench`: the environment failed to load
- `primeintellect/pydantic-adherence`: no reference answer or solution to test with
- `primeintellect/science-env`: its grader can't run on Windows (process pool); recheck on Linux
- `primeintellect/skywork-math`: its grader can't run on Windows (process pool); recheck on Linux
- `sami/countdown`: the answer key scores 0 in every format; it may not be a literal answer
- `siddharth899/clrs-algorithms`: the environment failed to load
- `tonic/deepconf`: the environment failed to load
- `tylergolato/geroprotector-ranking`: the environment failed to load
- `walln/graphwalks`: the answer key scores 0 in every format; it may not be a literal answer
- `wondering-camel/thematic-generalization`: the environment failed to load

### Grades correctly, but rejects reworded correct answers (7)

- `ibra-niang/low-resource-translation`: strict about format: rejects 100% of correct answers worded differently (e.g. 'Answer: X')
- `kunumi/GoodSirMath8k`: strict about format: rejects 80% of correct answers worded differently (e.g. 'Answer: X')
- `kunumi/mbti`: strict about format: rejects 60% of correct answers worded differently (e.g. 'Answer: X')
- `metavind/mini-sudoku`: strict about format: rejects 100% of correct answers worded differently (e.g. 'Answer: X')
- `primeintellect/lisanbench`: strict about format: rejects 60% of correct answers worded differently (e.g. 'Answer: X')
- `sgzsh269/fingpt-sentiment`: strict about format: rejects 100% of correct answers worded differently (e.g. 'Answer: X')
- `wambosec/mnist-adversarial`: strict about format: rejects 100% of correct answers worded differently (e.g. 'Answer: X')

### Grades correctly (21)

- `dev-team/gsm8k`
- `henriquegodoy/extract-zero`
- `kyleavery/capa`: doing nothing earns 0.0625 (the correct answer earns 1); check this is intended
- `maziyar/OpenMed_ADE`
- `maziyar/OpenMed_BioASQ`
- `maziyar/OpenMed_DDI`
- `maziyar/OpenMed_DDXPlus`
- `maziyar/OpenMed_HealthFact`
- `maziyar/OpenMed_MedDialog`
- `maziyar/OpenMed_MedMCQA`
- `maziyar/OpenMed_MedXpertQA`
- `maziyar/OpenMed_RadQA`
- `maziyar/OpenMed_UMLS`
- `primeintellect/ascii-tree`
- `primeintellect/reverse-text`
- `rose/arc-agi`
- `runes/temporal-bench`
- `shashwat23/ifbench`: doing nothing earns 0.325 (the correct answer earns 0.34); check this is intended
- `srthkdev/contract_nli_env`
- `srthkdev/legalbench`
- `will/gsm8k`
