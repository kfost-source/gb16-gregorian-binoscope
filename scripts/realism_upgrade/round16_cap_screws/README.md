# Round 16: bearing cap screws (28 December 2026)

Two screws of the altitude drive plate sat behind the hub where no key reaches them. They are gone, with their holes in the right bearing cap and the plate's two upper prongs. What and why: `docs/Current_Model_Changes.md`, section 1.7.

- `cloud/`: the new shapes (`parts/`), strength, way out of both caps and lift-out, calculated in the cloud; start with its `README.md`.
- `mod_capfix.py` (freecadcmd) checks the two shapes against the old ones and writes the change; `apply_fc_gui.py` and `apply_bl.py` put it into copies of the model pair (run one after the other, not together); `txt_edit.py` is the read-me inside the .blend.
- `chk.py` masses and balance, `cmpall.py` every part before against after. Result: only the plate and the cap changed, two screws gone, 2,221 parts, 299.89 kg with everything, balance unchanged.
- `path.py`, `plate_fe.py`, `post.py`: first trials on the PC, replaced by the cloud results.

Needs `ext/` and the common scripts as in round 15. Paths point at the scratch folder used at the time.
