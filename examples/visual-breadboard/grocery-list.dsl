version: breadboard/v1
P1 | place | Grocery list page | Add and mark items | app
P2 | place | Duplicate feedback state | Rejected add | app
P3 | place | Local storage boundary | Save and restore | storage
U1 | ui | Item input | Type draft | app | in=P1
U2 | ui | Add button | Submit item | app | in=P1
U3 | ui | Bought checkbox | Toggle bought | app | in=P1
U4 | ui | Hide-bought toggle | Toggle filter | app | in=P1
U5 | ui | Visible items list | Display | app | in=P1
U6 | ui | Duplicate message | Display | app | in=P2
N1 | nonui | Submit add request | Call | app
N2 | nonui | Check duplicate | Branch | app
N3 | nonui | Add item to list | Call | app
N4 | nonui | Update bought state | Call | app
N5 | nonui | Apply hide-bought rule | Call | app
N6 | nonui | Update hide-bought preference | Call | app
N7 | nonui | Update current list state | Call | app
N8 | nonui | Show current visible list | Call | app
N9 | nonui | Save list and filter state | Call | storage
N10 | nonui | Restore saved list and filter | Call | storage
S1 | store | Items | Array of items | app
S2 | store | HideBought | Boolean | app
S3 | store | ItemDraft | Draft text | app
U1 -> S3 : write
U2 -> N1 : control
U3 -> N4 : control
U4 -> N6 : control
S3 -> N1 : return
N1 -> N2 : control
N2 -> N3 : control
N2 -> P2 : navigate
P2 -> U6 : show
N3 -> N7 : control
N4 -> N7 : control
N6 -> N7 : control
N7 -> S1 : write
N7 -> S2 : write
N7 -> N9 : control
N7 -> N5 : control
N5 -> N8 : control
N8 -> U5 : return
N10 -> N7 : control
S1 -> N7 : return
S2 -> N7 : return
S1 -> N8 : return
S2 -> N8 : return
S1 -> N9 : return
S2 -> N9 : return
N10 -> S1 : write
N10 -> S2 : write
