"""Questions of the retrieval bank of `data/globex/`, in English. The engine and the rules of every term: scripts/dataset/retrieval_bank.py
and docs/QUESTION_BANKS.md ("Retrieval bank").

Each question says, with a condition over one commitment, what a correct answer contains. The questions are written as a
user would type them, not to match what the retriever understands today. They cover the same angles as the bank of
`lamanija` (same ids, same conditions), except the one that tests a Spanish word that is also a name particle ("van").
To add one, append a `Spec` here (the angle it covers goes in the coverage table of docs/QUESTION_BANKS.md) and run
`uv run scripts/dataset/retrieval_bank.py globex`.
"""

from datetime import date, timedelta

from scripts.dataset.retrieval_bank import (
    Context,
    Spec,
    any_of,
    between,
    dated,
    due_between,
    due_on,
    everything,
    in_project,
    no_project,
    nothing,
    overdue,
    to_whom,
    undated,
    what_has,
    who,
    with_user,
)


def specs(ctx: Context) -> list[Spec]:
    """Return the questions of the bank, in the order of the file."""
    user, boss, today = ctx.user, ctx.boss, ctx.today
    leonard, scorpio = ctx.person("Leonard"), ctx.person("Scorpio")
    skinner, marge, helen = ctx.person("Skinner"), ctx.person("Marge"), ctx.person("Lovejoy")
    manjula, milhouse, edna = ctx.person("Nahasapeemapetilon"), ctx.person("Van Houten"), ctx.person("Krabappel")
    frink, patty, selma = ctx.person("Frink"), ctx.person("Patty"), ctx.person("Selma")
    project = lambda name: in_project(ctx.projects, name)  # noqa: E731

    week = due_between(today, today + timedelta(days=6))
    next_week = due_between(today + timedelta(days=7), today + timedelta(days=13))
    month = due_between(today, ctx.month_end)
    friday = ctx.next_weekday(4)

    return [
        # -- person: how a person is named in the question
        Spec("person-surname", "person", "What commitments do I have with Skinner?", with_user(user, skinner)),
        Spec("person-first-name", "person", "What commitments do I have with Helen?", with_user(user, helen)),
        Spec("person-full-name", "person", "What commitments do I have with Manjula Nahasapeemapetilon?", with_user(user, manjula)),
        Spec("person-lowercase", "person", "commitments with milhouse", with_user(user, milhouse)),
        Spec("person-typo", "person", "What commitments do I have with Krabapel?", with_user(user, edna)),
        Spec("person-by-role", "person", "What commitments do I have with the Art Director?", with_user(user, marge)),
        Spec("person-conversational", "person", "Hey, when you can, can you tell me what commitments I have with Marge?", with_user(user, marge)),
        Spec("person-ambiguous", "person", "What commitments do I have with Bouvier?", any_of([with_user(user, patty), with_user(user, selma)], "")),
        Spec("person-two", "person", "What commitments do I have with Edna or with Frink?", any_of([with_user(user, edna), with_user(user, frink)], "")),
        Spec("person-accent", "person", "What commitments do I have with Frínk?", with_user(user, frink)),
        Spec("person-name-part-is-a-word", "person", "Which commitments for the van are due this week?", week),
        Spec("person-unknown", "person", "What commitments do I have with Ned Flanders?", nothing("Ned Flanders is not in the catalog")),
        # -- direction: who promised and who received
        Spec("direction-user-promised", "direction", "What did I promise to Leonard?", who(user) & to_whom(leonard)),
        Spec("direction-user-received", "direction", "What did Leonard promise me?", who(leonard) & to_whom(user)),
        Spec("direction-promiser-any", "direction", "What did Frink promise?", who(frink)),
        Spec("direction-promiser-any-dated", "direction", "Which commitments with a due date did Frink promise?", who(frink) & dated()),
        Spec("direction-promiser-any-my-demo", "direction", "What did Frink promise for my demo?", who(frink)),
        Spec("direction-promiser-any-request", "direction", "Can you tell me what Frink promised?", who(frink)),
        Spec("direction-recipient-any", "direction", "What was promised to Scorpio?", to_whom(scorpio)),
        Spec("direction-involves", "direction", "Which open commitments involve Skinner?", who(skinner) | to_whom(skinner)),
        Spec("direction-involves-first-person", "direction", "Which open commitments do I have that involve Skinner?", who(skinner) | to_whom(skinner)),
        Spec("direction-between-others", "direction", "What commitments are there between Frink and Manjula?", between(frink, manjula)),
        Spec("direction-directed-others", "direction", "What did Skinner promise to Scorpio?", who(skinner) & to_whom(scorpio)),
        Spec("direction-mine", "direction", "What do I have to do?", who(user)),
        Spec("direction-owed-to-me", "direction", "What is owed to me?", to_whom(user)),
        # -- hierarchy: people reached through the org chart
        Spec("hierarchy-boss-promised", "hierarchy", "What did I promise to my boss?", who(user) & to_whom(boss)),
        Spec("hierarchy-boss-received", "hierarchy", "What did my boss promise me?", who(boss) & to_whom(user)),
        Spec("hierarchy-boss-synonym", "hierarchy", "What commitments do I have with my supervisor?", with_user(user, boss)),
        Spec("hierarchy-boss-of-boss", "hierarchy", "What commitments do I have with the boss of my boss?", with_user(user, ctx.manager_of(boss))),
        Spec("hierarchy-boss-of-other", "hierarchy", "What did the boss of Edna promise?", who(ctx.manager_of(edna))),
        Spec("hierarchy-peers", "hierarchy", "What commitments do I have with my peers?", any_of([with_user(user, p) for p in ctx.peers()], "")),
        Spec(
            "hierarchy-reports-none",
            "hierarchy",
            "What commitments do I have with the people who report to me?",
            any_of([with_user(user, p) for p in ctx.reports()], "the user has no direct reports"),
        ),
        # -- date: periods, single days and the absence of a date
        Spec("date-today", "date", "What is due today?", due_on(today)),
        Spec("date-tomorrow", "date", "What is due tomorrow?", due_on(today + timedelta(days=1))),
        Spec("date-viene-is-not-next-week", "date", "What is coming this week?", week),
        Spec("date-next-week", "date", "What is due next week?", next_week),
        Spec("date-last-week", "date", "What was due last week?", due_between(today - timedelta(days=7), today - timedelta(days=1))),
        Spec("date-month", "date", "What is due this month?", month),
        Spec("date-overdue", "date", "Which commitments are overdue?", overdue(today)),
        Spec("date-undated", "date", "Which commitments have no due date?", undated()),
        Spec("date-weekday", "date", "What is due on Friday?", due_on(friday)),
        Spec("date-absolute", "date", "What is due on October 20?", due_on(date(today.year, 10, 20))),
        Spec("date-range", "date", "What is due between October 14 and 16?", due_between(date(today.year, 10, 14), date(today.year, 10, 16))),
        Spec("date-empty-day", "date", "What is due on October 17?", due_on(date(today.year, 10, 17))),
        # -- project: a project named fully, partly or not at all
        Spec("project-name", "project", "What commitments are there in the project El Barto?", project("El Barto")),
        Spec("project-partial-name", "project", "What is pending for Itchy & Scratchy?", project("Itchy & Scratchy Land")),
        Spec("project-none", "project", "Which commitments belong to no project?", no_project()),
        Spec("project-unknown", "project", "What commitments are there in the project Springfield Mall?", nothing("no project is called Springfield Mall")),
        # -- combination: two or three filters in one question
        Spec("combination-person-week", "combination", "What do I have this week with Leonard?", with_user(user, leonard) & week),
        Spec("combination-person-project", "combination", "What commitments do I have with Frink in the project Canyonero?", with_user(user, frink) & project("Canyonero")),
        Spec(
            "combination-person-project-week",
            "combination",
            "What do I have this week with Leonard in the project El Barto?",
            with_user(user, leonard) & week & project("El Barto"),
        ),
        Spec("combination-direction-date", "combination", "What is owed to me by tomorrow?", to_whom(user) & due_on(today + timedelta(days=1))),
        Spec(
            "combination-direction-person-weekday",
            "combination",
            "What did I promise to Leonard for Friday?",
            who(user) & to_whom(leonard) & due_on(friday),
        ),
        Spec("combination-boss-direction-week", "combination", "What do I owe my boss this week?", who(user) & to_whom(boss) & week),
        Spec("combination-overdue-person", "combination", "Which overdue commitments do I have with Patty?", with_user(user, patty) & overdue(today)),
        Spec("combination-undated-person", "combination", "Which commitments without a date do I have with Leonard?", with_user(user, leonard) & undated()),
        Spec("combination-project-month", "combination", "What is due this month in Whacking Day?", project("Whacking Day") & month),
        # -- group: a set of people named by area
        Spec("group-with-area", "group", "What commitments do I have with the people in Art?", any_of([with_user(user, p) for p in ctx.area("Art")], "")),
        Spec("group-promised-area", "group", "What did the Programming area promise?", any_of([who(p) for p in ctx.area("Programming")], "")),
        # -- topic: what the commitment is about, judged by the words of `what`
        Spec("topic-budget", "topic", "What commitments are there about the budget?", what_has("budget", "cost")),
        Spec("topic-bugs", "topic", "What commitments are there about bugs?", what_has("bug", "crash")),
        Spec("topic-person-festival", "topic", "What do I have with Leonard about the festival?", with_user(user, leonard) & what_has("festival")),
        # -- open: questions that do not narrow anything
        Spec("open-how-is-everything", "open", "How is everything going?", everything()),
        Spec("open-whats-going-on", "open", "What is going on in the studio?", everything()),
    ]
