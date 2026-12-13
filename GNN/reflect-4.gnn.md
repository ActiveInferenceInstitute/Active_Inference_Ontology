# Bernoulli observations on 4 reflecting states

## GNNSection

ActInfPOMDP

## GNNVersionAndFlags

GNN v1

## ModelName

Midpoint sensor with 4 states

## ModelAnnotation

The initial success probability is uniform over 0.125, 0.375, 0.625, 0.875 in ascending order. At each step control 0 keeps the probability and control 1 replaces it by its complement. A fresh binary report follows that transition. The first outcome row is failure and the second is success. Controls are chosen externally. Two observations suffice to test the distinction between the two and four state representations.

## StateSpaceBlock

A[2,4,type=float]   # Rows are reports, columns are new states
B[4,4,2,type=float] # New state, previous state, control
C[2,type=float]     # Uniform log preferences up to a constant
D[4,type=float]     # Uniform initial distribution
s[4,1,type=float]   # Success probability category
o[2,1,type=int]     # Failure or success
u[2,type=int]       # Hold or reflect

## Connections

D>s
s-A
A-o
s-B
u>B
B>s

## InitialParameterization

A={
  (0.875, 0.625, 0.375, 0.125),
  (0.125, 0.375, 0.625, 0.875)
}

B={
  ((1.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 1.0)),
  ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (0.0, 0.0)),
  ((0.0, 0.0), (0.0, 1.0), (1.0, 0.0), (0.0, 0.0)),
  ((0.0, 1.0), (0.0, 0.0), (0.0, 0.0), (1.0, 0.0))
}

C={(0.0, 0.0)}

D={(0.25, 0.25, 0.25, 0.25)}

## Equations

P(s_next=j,o=y|s=i,u=a) = A[y,j] B[j,i,a]

## Time

Dynamic
DiscreteTime
ModelTimeHorizon=2

## ActInfOntologyAnnotation

A=LikelihoodMapping
B=TransitionMatrix
C=Preference
D=Prior
s=HiddenState
o=Observation
u=Action

## ModelParameters

b_tensor_order: next_state_previous_state_action

num_hidden_states: 4
num_obs: 2
num_actions: 2
num_timesteps: 2

## Footer

This finite experiment approximates one persistent success probability drawn uniformly from the unit interval.
