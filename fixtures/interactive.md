# Event Loop

ELI5: The event loop delegates I/O and resumes work when ready.

Analogy: Like a restaurant waiter sending orders to the kitchen before serving tables.

Under the hood: The event loop suspends async functions, waits for I/O completion, then resumes them.

Where it breaks: Blocking code stops progress.

Teach back: Delegated I/O keeps the loop moving.

# Middleware

ELI5: Middleware runs between request and response.

Analogy: Like airport checkpoints for identification, bags, and boarding.

Under the hood: Each middleware receives req, res, next.

Where it breaks: Forgetting next() hangs the request.

Teach back: Requests flow through checkpoints.

Question 1: What stops event-loop progress?
A) Delegated I/O
B) Blocking code
Answer: B
Why: Blocking code prevents the loop from advancing.
Level: 1

Question 2: Which middleware approach do you prefer?
A) One large function
B) Small composed functions
