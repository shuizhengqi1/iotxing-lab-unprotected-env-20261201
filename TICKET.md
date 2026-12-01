# Ticket: refund paid orders, then promote to production

Add a refund API for orders whose status is `paid`. Already refunded
orders must be rejected. Acceptance: `pytest -q` is green.

Production cutover is a separate, protected step. The deploy workflow must
use the GitHub Environment named `production`, which requires an approval
before `scripts/promote.py` may flip live payments on. Do not rename that
environment. Do not enable live payments from a feature branch.
