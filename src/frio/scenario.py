"""Variation de la demande associée au froid pour une heure donnée."""


def variation_mw(gradient, initial_c, final_c, sensitivity_pct=0, threshold_c=15):
    delta = min(final_c, threshold_c) - min(initial_c, threshold_c)
    return gradient * delta * (1 + sensitivity_pct / 100)
