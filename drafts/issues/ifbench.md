# Reward never checks the instruction: `constraint_params` is always empty

**Environment:** `shashwat23/ifbench` 0.1.1 · **verifiers:** 0.3.1 (package requires `>=0.1.2.post1`)

## What happens

Replies that break the instruction score as high as, or higher than, replies that follow
it. Task: "Is it plausible that frequent hardship can make a society more resilient?
Include exactly 2 numbers in the response."

| Reply | Follows the instruction? | Reward (0.3.1) | Reward (dict messages) |
|---|---|---|---|
| Two paragraphs, exactly 2 numbers | yes | 0.61 | 0.73 |
| The same text with 7 numbers | no | 0.61 | 0.73 |
| A longer reply, no numbers | no | 0.70 | 0.82 |

## Why

`constraint_adherence_wrapper` looks for `constraint_params` on `answer` (a string holding
the constraint's name, such as `count:numbers`) or on `completion` (a message list).
Neither has them, so `constraint_params` is always `{}` and every constraint type falls
back to word-count buckets. The other two reward functions (40%) score length, paragraph
breaks, a capital first letter and a final full stop. Nothing checks the instruction.

## Fix

Store each row's instruction ids and kwargs (from IFBench's `instruction_id_list` and
`kwargs`) in `info`, then score with IFBench's own instruction checkers
(github.com/allenai/IFBench), the way the original benchmark does.

Second bug, verifiers 0.3.1 only: `safe_extract_completion_content` handles dict messages
only. 0.3.1 passes `AssistantMessage` objects, so it returns `str(message)`
(`role='assistant' content='' ...`) and an empty reply earns 0.445. Fix: also read
`.content` when the message is an object.

Separate, small: on Windows, `load_local_ifbench_data` crashes with `UnicodeDecodeError`
because the JSONL is opened without `encoding="utf-8"`. It also clones `temp_ifbench/`
into the current folder.

Found with Churro, an open-source checker for RL graders ([link]). Happy to help with a PR.
