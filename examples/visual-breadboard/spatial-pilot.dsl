version: breadboard/v1
P2.1 | place | Receipt | Result | app
P1 | place | Form | Entry | app
U1 | ui | Send | Submit | app | in=P1
U2 | ui | Error | Retry | app | in=P1
Q1 | decision | Valid? | Decision | app
S1 | store | Orders | Saved | db
U1 -> Q1 : control
Q1 -> P2.1 : yes
Q1 -> U2 : no
U2 -> U1 : control
Q1 -> S1 : write
S1 -> P2.1 : return
P2.1 -> P1 : navigate
