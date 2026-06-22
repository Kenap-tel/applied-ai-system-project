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

I used Claude as my AI assistant throughout this project.

**Correct AI suggestion:** Claude correctly identified that the hints were 
backwards in the check_guess function. When guess > secret it was showing 
"Go HIGHER!" instead of "Go LOWER!". I verified this by guessing 90 when 
the secret was 38 and confirming the correct hint appeared after the fix.

**Incorrect/misleading AI suggestion:** Claude initially suggested fixing 
the update_score function completely, but the score going slightly negative 
is actually intended game behavior — points are deducted for wrong guesses. 
I verified by playing the game and decided to keep the deduction logic

---

## 3. Debugging and testing your fixes

I verified fixes by running pytest in the terminal — all 6 tests passed. 
I also manually tested the game in the browser by guessing numbers higher 
and lower than the secret number to confirm hints were correct. Claude 
helped me generate pytest cases for check_guess, parse_guess, and 
update_score functions
---

## 4. What did you learn about Streamlit and state?

Streamlit reruns the entire script from top to bottom every time a user 
interacts with the app, like clicking a button or typing input. Session 
state is like a memory box that saves important values between those 
reruns — without it, variables like attempts and score would reset to 
zero every time the page refreshes.
---

## 5. Looking ahead: your developer habits

One habit I want to reuse is writing pytest cases after every bug fix to 
verify the fix actually works. Next time I would ask the AI to explain 
its reasoning before applying any suggested code change, rather than 
just accepting it. This project changed how I think about AI-generated 
code — it can have subtle, hard-to-spot bugs that look correct but 
behave incorrectly at runtime.
