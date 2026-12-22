"""Utilidades centralizadas de formato numérico (coma decimal ',') para CivilLab UNSAAC.

Cumple con la Observación 1 del INFORME 01-2026-LGBI-DAIC-UNSAAC y la normativa
INACAL / SLUMP sin mutar opciones globales de pandas ni depender del locale del SO.
"""

from typing import Dict, Optional, Union
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter


def fmt_num(
    valor: Union[int, float, np.number, None],
    decimales: int = 2,
    signo: bool = False,
) -> str:
    """Formatea un número real usando coma (',') como separador decimal."""
    if valor is None or pd.isna(valor):
        return "—"
    v = float(valor)
    if abs(v) < 10 ** (-(decimales + 3)):
        v = 0.0
    spec = f"+.{decimales}f" if signo else f".{decimales}f"
    txt = format(v, spec)
    if txt.startswith("-") and float(txt) == 0.0:
        txt = txt[1:]
    return txt.replace(".", ",")


def fmt_g(valor: Union[int, float, np.number, None]) -> str:
    """Formatea un número en notación compacta sin ceros finales innecesarios, con coma decimal."""
    if valor is None or pd.isna(valor):
        return "—"
    v = float(valor)
    if abs(v) < 1e-12:
        v = 0.0
    if abs(v - round(v)) < 1e-9 and abs(v) < 1e9:
        return str(int(round(v)))
    txt = f"{v:g}"
    if txt.startswith("-") and float(txt) == 0.0:
        txt = txt[1:]
    return txt.replace(".", ",")


def coma_formatter(decimales: Optional[int] = None) -> FuncFormatter:
    """Devuelve un FuncFormatter de Matplotlib determinista con coma decimal (',')."""

    def _formatter(x: float, pos=None) -> str:  # noqa: ARG001
        if not np.isfinite(x):
            return ""
        if abs(x) < 1e-12:
            x = 0.0
        if decimales is not None:
            return fmt_num(x, decimales=decimales)
        return fmt_g(x)

    return FuncFormatter(_formatter)


class TablaCivilLab(pd.DataFrame):
    """Subclase de DataFrame que conserva floats reales para cálculo y muestra coma decimal (',').

    No altera `pd.options.display.float_format` global ni los tipos numéricos subyacentes,
    preservando intactas las operaciones aritméticas, `.iloc` y pruebas unitarias.
    """

    _metadata = ["_precisiones"]

    def __init__(self, *args, precisiones: Optional[Dict[str, int]] = None, **kwargs):
        super().__init__(*args, **kwargs)
        if precisiones is not None:
            self._precisiones: Dict[str, int] = dict(precisiones)
        elif not hasattr(self, "_precisiones"):
            self._precisiones = {}

    @property
    def _constructor(self):
        return TablaCivilLab

    def _formatear_para_display(self) -> pd.DataFrame:
        df_vis = pd.DataFrame(self.copy())
        precisiones = getattr(self, "_precisiones", None) or {}
        for col in df_vis.columns:
            serie = df_vis[col]
            if col in precisiones:
                dec = precisiones[col]
                df_vis[col] = serie.apply(
                    lambda v: (
                        "—"
                        if pd.isna(v)
                        else (fmt_num(v, dec) if isinstance(v, (int, float, np.number)) and not isinstance(v, bool) else str(v))
                    )
                )
            elif pd.api.types.is_float_dtype(serie):
                df_vis[col] = serie.apply(lambda v: "—" if pd.isna(v) else fmt_g(v))
            elif serie.dtype == object:
                df_vis[col] = serie.apply(
                    lambda v: fmt_g(v) if isinstance(v, (float, np.floating)) and not pd.isna(v) else v
                )
        return df_vis

    def to_string(self, *args, **kwargs) -> str:
        return self._formatear_para_display().to_string(*args, **kwargs)

    def _repr_html_(self) -> str:
        return self._formatear_para_display()._repr_html_()

    def __repr__(self) -> str:
        return self._formatear_para_display().__repr__()

    def __str__(self) -> str:
        return self.to_string()
