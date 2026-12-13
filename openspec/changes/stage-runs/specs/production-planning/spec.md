## MODIFIED Requirements

### Requirement: Batches of orders
A batch made by a run of an order (end-product-inventory "Batches") SHALL belong to that order, and to no other. The order page lists, with each run, the batches it made, and the batch page links the run and its order; each run of a planned or running order offers to record a batch it made, as `task-tracker` and `end-product-inventory` state.

#### Scenario: A batch from an order's step
- **WHEN** a signed-in user opens the batch form of the run of the last stage of a running order of `(E)-Cinnamic acid`, and saves the form with the number `KL0412` and the amount `2` g
- **THEN** a batch `KL0412` of `(E)-Cinnamic acid`, made in the lab by that run, exists with its flask holding `2` g, and the order's page and the batch's page link to each other

#### Scenario: A batch without a run
- **WHEN** a signed-in user records a made batch of `(E)-Cinnamic acid` without a run while an order of `(E)-Cinnamic acid` is running
- **THEN** neither the order's page nor the batch's page links the other
