# Exact message costs for correcting alternating predictions with bounded switching

An error alarm alone can leave every correction unsafe. In a full-block
model with at most $K$ switches, an encoder that sees the clean response
needs exactly $K+1$ messages to guarantee a strict improvement. With shared
randomness, two messages suffice for positive expected improvement, at the
cost of sometimes making no correction. This worked example extends a
three-sample adaptive filtering problem. It makes no priority claim.

## Start with a falsifiable implication

If every admissible clean response differs from the prediction, must there
be a correction that helps **every** admissible response?

Use a unit input and an unknown scalar gain. Let the clean response $f$
change at most once in three samples, with total variation at most 2.
The baseline prediction is $b=(0,1,0)$. The disturbance is arbitrary, so
both worlds below can give exactly the same measured target, even all zeros.
The rule sees the input, target and baseline for the entire block.

At least one adjacent pair of $f$ is equal. Fitting a constant to 0 and 1
costs at least $1/2$ in total squared error, attained by $(1/2,1/2,0)$.
Thus the RMS error is at least $1/\sqrt{6}$. Yet the midpoint of the two
admissible worlds $f^+=(0,2,2)$ and $f^-=(0,0,-2)$ is $b$. Define savings
$G_f(z)=\|b-f\|^2-\|z-f\|^2$. For *every* corrected block $z$,

$$
\frac{G_{f^+}(z)+G_{f^-}(z)}{2}=-\|z-b\|^2.
$$

Any nonzero correction hurts at least one world. This refutes the implication.
Requiring genuine clean feedback or bounded noise could remove one world.
If $K=0$ switches are allowed, averaging a known constant pair already works.

## Ask what extra information buys the missing action

Fix an integer $K\ge1$ and put $r=K+1$. Index samples from 0 to $r$.
Use the alternating baseline $b=(0,1,0,1,\ldots)$, at most $K$ changes
and $\sum_{i=1}^r |f_i-f_{i-1}|\le r$. Keep the same observation model.
An encoder knows $f$ and may send **one of $M$ messages** before the
decoder commits the whole block. There is no other information about $f$.
For a fixed visible transcript, the decoder therefore has at most $M$
possible output vectors. Start with deterministic rules.

**Claim.** The fewest messages allowing $G_f(z)>0$ for every allowed $f$
is exactly $K+1$. The same number attains the largest possible worst-case
saving, $1/2$. The fixed-length message cost is $\lceil\log_2(K+1)\rceil$
bits. The assumption that an informed encoder exists is a change to the
original task. Deploying such a rule would require a source for the message.

### Construction and the value of a bit

There are $r$ adjacent pairs and at most $r-1$ changes. Send the index
of any equal pair. Replace just that pair of baseline entries by $1/2$.
For any common clean value $a$, the saving is
$a^2+(1-a)^2-2(a-1/2)^2=1/2$.

For each pair $i$, the resulting output $z^{(i)}$ is itself admissible.
Only that pair is equal and no adjacent difference exceeds 1. At
$f=z^{(i)}$ the entire baseline loss is $1/2$. No method can save more
there, even given $f$. With integer outputs, any two numbers approximating
those half entries cost at least $1/2$ together. Even full knowledge then
fails to guarantee strict savings. One fractional bit suffices for the
construction. Output precision and message length are separate resources.

### Why fewer messages cannot ensure even a tiny improvement

Fix the all-zero measured target. Consider clean responses $Ds$ with

$$
(Ds)_0=0,\qquad (Ds)_j=\sum_{i=1}^j(-1)^{i+1}s_i,\qquad
s_i\ge0,\quad \sum_i s_i=r,\quad \min_i s_i=0 .
$$

Every such response is allowed. We have $b=D\mathbf{1}$.
For any $M\le K$ proposed outputs write $u_j=z_j-b$. On the
$K$-dimensional space $H=\{v:\sum_i v_i=0\}$, form the linear map
$L(v)=(\langle u_j,Dv\rangle)_{j=1}^M$.

There is a nonzero $v\in H$ with $L(v)\le0$ componentwise. If the rank
is less than $K$, take a nonzero kernel vector. Otherwise $M=K$ and
$L$ is invertible, so solve $L(v)=-\mathbf{1}$. Since $v$ has a negative
entry, $t=\min_{v_i<0}(-1/v_i)>0$ places $s=\mathbf{1}+tv$ on the
boundary described above. A **single** $f=Ds$ defeats the entire codebook,

$$
G_f(z_j)=2t\langle u_j,Dv\rangle-\|u_j\|^2\le0 .
$$

The order matters. Choosing a different adversary after seeing the encoder's
message would leave open the possibility of a clever encoder. Decoder-private
randomization with finite second moments cannot help in expectation either.
Replacing each randomized output with its conditional mean can only decrease
squared loss when its randomness is independent of the encoder and world.

### Change one quantifier and try to break the theorem

Let the world be fixed **before** an independent random pair index is
revealed to both sides. The encoder can now send one bit saying whether
that pair is equal. Average the pair only on yes. Every outcome avoids harm
and the expected saving for every $f$ is at least $1/(2r)$. For $K>1$
this beats the preceding message count **for strictly positive expected
saving**. It can return zero on an individual draw.

Full expected saving $1/2$ still requires $r$ messages. On each of the
$r$ distinct closest worlds $z^{(i)}$, equality forces exact recovery
almost surely. Intersect these finitely many probability-one events.
At any common random seed in the intersection the decoder must be able
to emit all $r$ outputs. This explains precisely which lower bound survived.

### A sharp success probability under a safety constraint

The preceding construction suggests a new objective. Require $G_f(z)\ge0$
on every draw for every allowed signal. How often can we guarantee the
**full** saving $G_f(z)\ge1/2$? Use the same informed encoder, arbitrary
disturbance and one block. The signal and observations are fixed before
the shared draw. For a budget of $M\ge1$ messages the largest worst-case
success probability is

$$
p^*(M)=
\begin{cases}
(M-1)/r & 1\le M<r,\\
1 & M\ge r .
\end{cases}
$$

**Upper bound.** Fix the all-zero measured target again. For any draw
with $M<r$, the decoder must include the unchanged baseline in its
codebook. Otherwise the dimension argument above gives one admissible
signal with strictly negative saving for every message, violating safety.
This holds separately for each draw because safety is required on every
draw. At most $M-1$ outputs remain. On the $r$ closest signals $z^{(i)}$,
a full saving requires exact recovery. The average success probability
over a uniform choice of those signals is at most $(M-1)/r$, so at least
one **fixed** signal has success probability no larger than this.

**Attainment.** For $M<r$, draw a uniform subset of $M-1$ distinct pair
indices. Send a matching index if any selected pair is equal, otherwise
signal no change. Every signal has at least one equal pair, and any one
such pair is drawn with probability $(M-1)/r$. For $M\ge r$ send an equal
pair directly. The final message can dispense with the fallback because
the whole set of pairs is covered.

For $K=2$, the values for one, two and three messages are $0,1/3,1$.
The proof addresses a threshold probability. It does not establish the
optimal expected saving for intermediate budgets. Allowing occasional
harm also changes the upper-bound argument.

### Replace the informed encoder with a physical bound

Access to the clean response may be unrealistic. Keep the alternating
baseline and let the total variation budget be $V\ge0$ instead of $r$.
For strict whole-block improvement the deterministic message requirement
drops from $r$ to **one** (zero transmitted bits) exactly when $V<r$.

For $V\ge r$ the original lower-bound family still fits, and the equal-pair
decoder never used the variation budget. For $V<r$ define $q$ by
$q^\top f=\sum_{i=1}^r(-1)^{i+1}(f_i-f_{i-1})$. Then $q^\top b=r$,
$q^\top f\le V$ and $\|q\|^2=4r-2$. Set $t=(r-V)/\|q\|^2$. The fixed edit
$z=b-tq$ gives

$$
G_f(z)=2tq^\top(b-f)-t^2\|q\|^2\ \ge\ (r-V)^2/(4r-2)>0.
$$

This is a sufficient saving, with no optimality claim on its size. It
requires a trustworthy variation bound and a whole-block loss. If savings
must be nonnegative **at every prefix** without any message, no first edit
is possible even for $V=0$. At the first edited sample, a constant clean
response equal to that sample's baseline is still compatible with the
entire observation. The edit strictly increases that prefix's loss.
Changing the delivery condition changes the answer.

## Reproduce and inspect the limits

From the skill directory run `python examples/switching.py`. It searches
for the shortest inadmissible binary trace for $K=1,\ldots,5$, constructs
the decoder and solves for rational adversarial worlds against smaller
example codebooks. It also enumerates all subsets in the randomized
construction on the closest signals. For $K=2$ the first line of that case reads
`k=2 b=(0, 1, 0, 1) messages=3 bits=2 gain=1/2`.
Any shorter binary trace has at most $K$ changes and meets the variation
bound, explaining the pattern. The general proof above supplies the
universal quantifiers. The finite [code](switching.py) is a regression
check. No random test data, third-party review or hardware are involved.
