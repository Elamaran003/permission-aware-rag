# Platform Architecture Overview

## Data Stores

The primary database is PostgreSQL with a read replica in a second region.

## Recovery

The recovery point objective is 5 minutes and the recovery time objective is 2 hours.
