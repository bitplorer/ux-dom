- ux-valio is pinned at its newest commit, 6c4987b. Its `EmailValidator` refuses more than 254 characters, and on
  Windows it brings `tzdata`, which `TimezoneValidator` needs there.
