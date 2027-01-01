"""Generate the independent Paris study in assets/generated. No reference file is read."""

import return_street, facades, terminus, avenue, kit, finishes_paris, tower

b = kit.Set()
finishes_paris.setup(b)
tower.model(b)
facades.model(b)
terminus.model(b)
avenue.model(b)
return_street.return_row(b)
return_street.furniture(b)
b.finish()
