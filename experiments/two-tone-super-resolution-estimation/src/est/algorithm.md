# Formulas, numerical approximations, and priors

## Position model

Each record is independent, with complex signal

$$
y_j=a_- e^{it_j(c-s)}+a_+e^{it_j(c+s)}+n_j,\quad
t_j=(2j-9)/9,\quad j=0,\ldots,9,\qquad d=2s.
$$

The unknowns include two frequencies and two complex amplitudes. Positions lie in $[-\pi/2,\pi/2]$. The data are divided by their Euclidean norm before entering the estimator; the estimator does not exploit the fact that the generator fixes the absolute amplitude of the weaker tone to one. The amplitude ratio is log-uniform from 1 to 115, and the initial phases are independent and uniform. Integrating out the unknown common amplitude as a nuisance parameter on a logarithmic scale gives a complex-plane density factor proportional to $1/(|a_-|^2 |a_+|^2)$, subject to the amplitude-ratio restriction. This is a scale-invariant modeling choice.

## Analytically integrating out the disk radius

Let $w=\min(|a_-|,|a_+|)$ and let $r_j$ be the residual for a given frequency and amplitude pair. Conditional on $R=\sigma w$, each noise sample is independently uniform by area within a disk of radius R. Take $\sigma$ to be log-uniform between 0.002 and 0.1. Define

$$
L=\max(0.002w,\max_j|r_j|),\qquad U=0.1w.
$$

For ten complex samples the conditional density is proportional to $R^{-20}$. Integrating over the logarithm of the radius yields

$$
\mathcal L \propto \mathbf{1}_{L<U}\int_L^U R^{-20}\,d\log R
=\mathbf{1}_{L<U}(L^{-20}-U^{-20})/20 .
$$

This step is analytic. In the implementation, m is $10 L^2$, and A and B are ten times the powers of the two tones. The smaller of A and B multiplied by 0.01 is $10 U^2$. The code computes ratios to avoid overflow from high powers. In the Gaussian-noise experiment the same disk rule is used directly, so the experiment includes model mismatch.

## Primary method for this round

The three disjoint true-gap ranges, in order, are A [0.075,1.65], B [0.03,0.075], and D [0.01,0.03]; C is their union. Boundary points have probability zero under the continuous distribution. The estimator receives neither the group label nor the true gap. The method explicitly exploits the known common support, breakpoints, noise model, and amplitude-ratio distribution. Adaptive, the previous round's method using only a soft gap constraint, is included as a comparator. The normalized conditional density used in the derivation is given in Section 2 of [the upper-bound derivation](../check/theorem.md).

1. On each side of the single-tone fitted position, use 112 center positions with cubic concentration for quadrature. Farther away, retain uniformly spaced search points. Given a center, set $u=4\sin^2(s/9)$ and use even-odd symmetry to express the projection as a low-degree polynomial. Choose the retained region based on the residual, concentrate points near the potential strong-tone trajectory, and stagger positions by the golden ratio on each row to reduce the chance that all candidates on a row land on the same gap boundary.
2. Whiten the offsets of the complex amplitudes from their least-squares solution using the norms of the two columns, so the residual sum of squares becomes $E(1+\Vert\delta\Vert^2)$. Allocate 65,536 deterministic four-dimensional quadrature points to candidate frequency pairs according to their approximate relative mass. The component power share and the angles are uniform; the radial variable $\Vert\delta\Vert^2/(1+\Vert\delta\Vert^2)$ follows a Beta(2,8) distribution. Divide out the proposal weighting and multiply by the disk likelihood and amplitude prior. Candidate-generation ideas from integration variants B and C are retained, but the final weights come directly from approximate integration.
3. Multiply the density relative to $d\log d$ on segments A, B, and D by constants $q_A,q_B,q_D$. The primary method selects 9, 8, and 4; the code divides them by 3. The segment weights come from development experiments, are fixed in advance, and are applied unchanged to every waveform. There is no trained network or input-dependent table of fitted coefficients. Given the prior, each candidate's weight is still governed by the disk residuals over the entire waveform.
4. Candidate $(c,s)$ has prediction hit region $(c-2s,c)\times(c,c+2s)$. Center the coordinates at the inverse-gap-weighted center and set the scale from the candidate gaps, then transform the two position coordinates separately using $\phi(t)=t/(1+|t|/48)$. Accumulate rectangle-coverage weights on a 49 × 49 grid, smooth in a neighborhood of the peak, and apply the inverse transform. Use the weighted mean when candidates are clustered. If there is no valid integrated mass, retain the continuous-search output and score it. Both this decision rule and finite-step quadrature have numerical error.

The same integrator calculates the following five rules in one pass. Only Primary is the primary method; the others are comparators measuring weighting trade-offs.

| Program | A segment | B segment | D segment | Description |
|---|---:|---:|---:|---|
| Target | 3 | 2.4 | 0.975 | Same proportions as this round's auxiliary upper bound |
| Primary | 3 | 8/3 | 4/3 | Primary result |
| Tradeoff | 3 | 2.6 | 1.25 | Intermediate weights |
| Original | 3 | 2 | 1 | Proportions of the preceding round's auxiliary upper bound |
| EqualAB | 3 | 3 | 1.5 | Equal weights for the original and small-gap ranges |

The code retains some older comments from the framework. In particular, the comment in disk.cpp saying the support extends to zero is obsolete; the actual range is controlled by the lower and upper limits and the hard truncation of half. All algorithms use the same waveforms and loss, but conventional comparators do not exploit all distribution information to the same extent. This report must not be interpreted as a verified public state-of-the-art result.

## Comparison methods

UE is unitary ESPRIT, GridML is finite-grid maximum likelihood, and CML is continuous profile search. Vote is an early fitting variant, while BankB and BankC are two earlier independent integration branches. Analytic and Adaptive are the earlier analytic integration method and the preceding slope-curvature adaptive integration method, respectively; both have a soft small-gap prior. Aware applies segment weights 3, 2, and 1 to the earlier integrator. Comparing Original and Aware helps isolate the influence of the numerical method. The approximate integration near endpoints also changed between them. The primary program loads only disk.so and profile.so; the remaining dependencies are used for the complete comparison.
