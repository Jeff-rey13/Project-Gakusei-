# Where the answers miss

The first 50 SQuAD v1.1 questions, in sample order, where the best method
(hybrid + re-ranker, top 5 passages, qwen3:4b) did not get an exact match.
Each was sorted by reading the question, the gold answers, the model's answer
and the gold paragraph. "Gold passage seen" means the paragraph holding the
gold answer was among the five passages the model was given.

| Category | Count | Questions |
|---|---|---|
| Phrased differently: the answer is right but longer or worded differently from the gold span | 39 | 2, 3, 4, 6–10, 13–16, 18, 20, 22–25, 28–30, 32–41, 43–50 |
| Right passage, wrong answer | 7 | 1, 11, 12, 19, 21, 26, 42 |
| Wrong passage: the gold paragraph wasn't retrieved | 2 | 5, 17 |
| Ambiguous question: several answers fit, the model gave a different valid one | 1 | 27 |
| Model call failed (Ollama returned HTTP 500) | 1 | 31 |

## What this says

- **Most misses are scoring, not mistakes.** In 39 of 50 the answer holds the
  gold answer, but the model quoted the whole clause: "233 paintings" for
  "233", "By 1985" for "1985", "The battle ended inconclusively, with both
  sides withdrawing from the field" for "ended inconclusively". Exact match
  scores all of these as 0 and token F1 gives partial credit, so both
  understate how often a reader gets the right answer.
- **Retrieval is rarely the problem.** The gold paragraph was missing in only
  2 of 50. This agrees with the ceiling run: given the gold paragraph, F1 rises
  only from 0.618 to 0.670.
- **The real errors are reading errors.** In the 7 genuine misses the model had
  the right paragraph but answered from the wrong sentence (Q19: "What did he do
  with Wardenclyffe?" → "sought funding" instead of "sold"), or quoted the
  sentence around the answer without the answer itself (Q21: the sentence about
  Sunday Night Football, without "2006"). A larger model is the obvious fix;
  the quote check can't catch these because the quote is real.

## The questions

| # | Question | Gold | Model |
|---|---|---|---|
| 1 | How might gravity effects be observed differently according to Newton? | at larger distances | the acceleration of the Moon … inverse square law |
| 5 | How many other important people sent letters? | more than 70 | (restated the question; quote not found) |
| 11 | What types of engines are steam engines? | external combustion | reciprocating piston type steam engines |
| 12 | In what process are electrons recycled? | cyclic photophosphorylation | electrons are recycled |
| 17 | What chemical element was the cause of the Apollo 1 disastrous outcome? | pure O | cabin fire during a prelaunch test |
| 19 | What did he do with Wardenclyffe? | sold | Tesla sought funding from Morgan to build Wardenclyffe |
| 21 | When did Sunday Night Football premiere on NBC? | 2006 | Sunday Night Football, which moved to NBC that year |
| 26 | Which study showed double the rate of anxiety? | 2012 study | teachers experienced double the rate of anxiety … |
| 27 | What is the name of one type of prime where p+1 or p-1 takes a certain shape? | primorial, Fermat or Sophie Germain primes | Mersenne primes |
| 31 | Who did Newton get a pass to in the Panther starting plays of Super Bowl 50? | Ted Ginn Jr. | (model call failed) |
| 42 | What caused the US public to condemn the occupation of the Philippines? | war | business, labor and government leaders … condemn |

The other 39 follow the pattern above: the gold answer plus surrounding words.
