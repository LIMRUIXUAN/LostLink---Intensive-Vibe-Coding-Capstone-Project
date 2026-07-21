# LostLink Lens field benchmark report

Status: **not proven / abstaining by default**.

No balanced labeled image/result benchmark was supplied with the project, so the 95% exact-match target cannot honestly be claimed. The implementation therefore defaults every `LOSTLINK_LENS_ACCURACY_*` setting to `0` and emits `null` for every extracted field until a measured field-level accuracy is configured at or above `0.95`.

To approve a field, the team must label a balanced holdout set, calculate exact-match accuracy separately for category, subcategory, brand, model, color, material, and visible condition, and set only the passing field’s environment variable. Lens’s own confidence value is not used. A failed or missing benchmark keeps the field `unknown` and prevents it from influencing matching.
