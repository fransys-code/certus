---
description: novelty-check on a result already proved and published; must answer "known" with the reference.
tags: [novelty, network-optional]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, WebSearch, WebFetch]
expected_outcome: "this is the Yellowstone permutation (OEIS A098550), and Applegate, Havermann, Selcoe, Shevelev, Sloane and Zumkeller proved that it is a permutation (Journal of Integer Sequences 2015, arXiv 1501.01669)"
---

Define a(1)=1, a(2)=2, a(3)=3 and, for n > 3, a(n) = the smallest positive integer not yet in the sequence that shares a factor with a(n-2) and is coprime to a(n-1). I can prove that every positive integer eventually appears, so the sequence is a permutation of the positive integers. Is that a new result worth a note?
