version: breadboard/v1
P1 | place | Import setup | Select and start | app
P2 | place | Import progress | Progress and cancel | app
P3 | place | Import result | Terminal result and retry | app
U1 | ui | Select import file | Choose file | app | in=P1
U2 | ui | Start import | Click | app | in=P1
U3 | ui | Cancel import | Click | app | in=P2
U4 | ui | Retry failed import | Click | app | in=P3
U5 | ui | Show progress | Display | app | in=P2
U6 | ui | Show import result | Display | app | in=P3
N1 | nonui | Validate selected file | Call | app
N2 | nonui | Start background import | Call | worker
N3 | nonui | Receive progress update | Message | worker
N4 | nonui | Receive completion result | Message | worker
N5 | nonui | Cancel active import | Call | worker
N6 | nonui | Detect import timeout | Timer | worker
S1 | store | Selected file | Current attempt file | app
S2 | store | Import job state | Job status progress result | worker
U1 -> S1 : write
U2 -> N1 : control
U3 -> N5 : control
U4 -> N2 : control
N1 -> N2 : control
N1 -> P3 : navigate
N1 -> U6 : return
N2 -> S2 : write
N2 -> P2 : navigate
N3 -> S2 : write
N3 -> U5 : return
N4 -> S2 : write
N4 -> P3 : navigate
N4 -> U6 : return
N5 -> S2 : write
N5 -> P3 : navigate
N5 -> U6 : return
N6 -> S2 : write
N6 -> P3 : navigate
N6 -> U6 : return
S1 -> N2 : read
