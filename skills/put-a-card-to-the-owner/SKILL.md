---
name: put-a-card-to-the-owner
description: Write one question for the owner that he can answer in ten seconds - one question, your pick, both sides, what a yes does, how to undo it, under 120 words - after first testing whether he needs to be asked at all. Use when a job ends in a decision that is his, when a brief says "write the card", "FOR-YOU.md", "ask the owner", "one yes or no", "get his approval" or "put it to the owner", when several cards should become one, and when a card came back "later" or confused him. Money, anything public, deletion, access and messages to people are always his to answer. Skip for placing the card on a dashboard and for writing down an answer already given.
---

# Put a card to the owner

The owner reads cards on a phone between other things. We once had 39 cards and 4,628 words waiting; a review showed that 8 cards and 1,561 words would do. Every card he did not need makes the next one slower.

## 1. Does he need to be asked?
| It is | Then |
|---|---|
| Spending, a price, a payment | **His.** Always a card |
| Public: publish, upload, post, change words people can see | **His** |
| Deleting for good | **His** |
| Access, passwords, security, permissions | **His** |
| A message to a person, or anything in his name | **His** |
| Switching an agent off, a new schedule | **His** |
| Something only he knows ("was this you?") | His. Ask once, with the whole list on one card |
| Taste or method inside work he already approved | The maker picks and logs it. No card |
| Can be undone, costs nothing, nobody outside sees it | The lead decides and logs it with its undo |
| Already answered | Find the line in the ledger. Do not ask again |
| Our own work is not finished or not tested | Not yet. Finish it first |

If you are unsure whether it is his, it is his. Nobody answers for him, and silence is not a yes. Keep his standing rules in one file and read it first.

## 2. Write it
- **The question:** one, answered by yes or no. It says what happens, not the name of the job. If both options can be done, it is not an either-or.
- **My pick:** yes or no, and one line of reason.
- **For and against:** the best case against your pick, honestly. Put the worst line from the job's Gaps here, in plain words.
- **If you say yes:** what happens, when, and who can see it.
- **Undo:** how, or "this cannot be undone".
- **Yes, no, or something else?**

Under 120 words in all. No paths, job numbers or workshop words. Details go behind the link.

```text
Switch off twelve old scheduled agents?
My pick: yes. Nobody has used anything six of them wrote, and three serve a project you have parked.
Against: three old asks of theirs close too: an audio version, a paid video and one unfinished episode.
If you say yes: they stop running. Nobody outside sees a difference.
Undo: switch any one back on. Nothing is deleted.
Yes, no, or something else?
```
(An example in the right shape, not a live card.)

## 3. Check it
1. `python3 <this skill's folder>/scripts/check_card.py CARD.json`, or `LIST.json <card id>` for one in a list. The card is JSON with `id`, `recommendation` (the question), `why` (the rest) and `pick`. FIX lines must go. LOOK lines are for you to judge. It reads words, not truth.
2. **Every number is fresh and for this exact thing.** No fresh price means "price not known", and then you do not ask for a yes.
3. "Ready", "safe" and "live" have each been tested.
4. If he must do a step himself: why only he can, what he will see, and a prompt that works today.
5. Hand over `FOR-YOU.md` and the JSON card. Whoever keeps the list places it.

## 4. After he answers
- His exact words are recorded before anyone acts. A yes covers this question only.
- "Later": change something before it comes back, such as the date, the prompt or the size of the step.
- "Something else" is an instruction. Do that, not your pick.

## Traps already hit
| Trap |
|---|
| The gap "screening is by file name only" was in the report but not on the card. He said yes to something he had not been told |
| A price on a card was half of what the thing really cost |
| "Pause renders" against "test cards": he could have both. The card hid that |
| Three cards waited on one missing thing. One card replaced them |
| A card asked for something that was no longer possible |
| Pressed Later because he could not find the prompt. With a better one he pressed Done |
| One quote was used for 17 decisions it did not answer |

Never on a card: account balances, what a private paper says, or the names of his family.
