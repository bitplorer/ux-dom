- **Words of Alpine and Vue are read only in `x_*` and `v_*` names (#169).**
  `data_transition_enter` writes `data-transition-enter` instead of `data-transition:enter`,
  and `x_bind=` alone writes `x-bind` instead of raising `InvalidAttributeName`.
