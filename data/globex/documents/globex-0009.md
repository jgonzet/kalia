---
id: globex-0009
type: meeting
date: 2026-09-24
participants: Frank Grimes, Seymour Skinner, Professor Frink, Edna Krabappel, Manjula Nahasapeemapetilon
---
Skinner: Let's get to the point, there's a lot to cover. The El Barto co-op netcode, reconnections and sync. Frink, you first, since you have the summary.

Frink: Yes. From what I put together in the sync summary for today, the big problem is reconnection. When someone drops and comes back, the client is left with a stale state and the server takes a while to notice. It showed very clearly in the alpha on the 18th with two players.

Skinner: And today, when one player drops, the other one is left waiting.

Frink: Worse. The match breaks. What we should do is give a grace period: if you come back within a few seconds, you pick up where you were. In principle that's not complicated, but it touches several things.

Skinner: Can you put that proposal together?

Frink: Sure, I'll put together the reconnection proposal with a grace period in three weeks.

Skinner: Perfect.

Edna: I have a question about that. For the server to sync movement, the movement events have to be something that can be read from outside. Right now they're buried inside the character controller.

Frink: That's true, without that I can't sync anything.

Edna: Then I'll expose the movement events so you can sync them, on Tuesday the 13th.

Frink: Great, thanks. That unblocks me.

Skinner: There's something else. We can't test reconnections properly if we don't have a way to force network problems. Manjula, is that something you can do?

Manjula: A tool that simulates packet loss, yes. It's not hard, but I have to see how to hook it into the game. I'll have it built for you by October 20.

Skinner: That works for me.

Frank: I don't touch code in any of this, but the testing part worries me. With so many new things, QA has to put real time into it. Skinner, I'll arrange QA hours with Milhouse to test the netcode, so when the pieces are ready there are already people testing.

Skinner: Excellent. That's what I was missing.

Frink: One more thing, are we going to want to play with more than two players?

Skinner: For now the goal is two, we'll see later. We shouldn't open another front.

Edna: Good. Two is already plenty of trouble.

Manjula: Exactly.

Skinner: Well, that's it then. Thanks, everyone.
