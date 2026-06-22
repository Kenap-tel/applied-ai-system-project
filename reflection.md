# 💭 Reflection: Game Glitch Investigator

Answer each question in 3 to 5 sentences. Be specific and honest about what actually happened while you worked. This is about your process, not trying to sound perfect.

## 1. What was broken when you started?

- What did the game look like the first time you ran it?
- List at least two concrete bugs you noticed at the start  
  (for example: "the hints were backwards").

**Bug Reproduction Log**

Document at least 3 bugs you found. Add rows as needed.

| Input |          Expected Behavior | Actual Behavior | Console Output / Error |
|-------|-------------------|-----------------|------------------------|
|Started new game|Attempts left:8     Attempts left:4    none
|Guess of 50(secret=68)|"Go Higher"hint "Go lower"hint   none
|After several guesses | Positive score  Score of-15     none

---

## 2. How did you use AI as a teammate?

**Correct AI suggestion:** Claude correctly identified that the hints were 
backwards in check_guess — when guess > secret it was showing "Go HIGHER!" 
instead of "Go LOWER!". I verified this by guessing 90 when the secret was 
38 and confirming the correct hint appeared after the fix.

**Incorrect/misleading AI suggestion:** Claude initially suggested the 
update_score function needed fixing but the scoring logic still deducts 
points on every wrong guess. I verified by playing the game and watching 
the score go negative, so I accepted this as intended game behavior.

---

## 3. Debugging and testing your fixes

I verified fixes by running pytest and all 6 tests passed. I also manually 
tested the game in the browser by guessing numbers higher and lower than 
the secret to confirm hints were correct. AI helped me generate the pytest 
cases for check_guess, parse_guess, and update_score.
---

## 4. What did you learn about Streamlit and state?

- How would you explain Streamlit "reruns" and session state to a friend who has never used Streamlit?

---

## 5. Looking ahead: your developer habits

- What is one habit or strategy from this project that you want to reuse in future labs or projects?
  - This could be a testing habit, a prompting strategy, or a way you used Git.
- What is one thing you would do differently next time you work with AI on a coding task?
- In one or two sentences, describe how this project changed the way you think about AI generated code.
