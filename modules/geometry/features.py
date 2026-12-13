"""Geometry controls and dimensions; independent of presentation/solver."""
from types import MappingProxyType

COIN_DEFAULTS = {"coin_electrode_d": 14.,
                 "coin_li_d": 15.6, "coin_sep_d": 16., "coin_stack_h": .5}
COIN_FIELDS = tuple(COIN_DEFAULTS)
DIMENSIONS = MappingProxyType({"cyl": ("cell_d", "cell_h"), "coin": ("coin_d", "coin_h"), "pris": ("pris_L", "pris_W", "pris_T"), "pouch": ("pouch_L", "pouch_W", "pouch_T")})
CAPTURE_FIELDS = ("cell_d","cell_h","pris_L","pris_W","pris_T","pouch_L","pouch_W","pouch_T","enable_pack_checkbox","num_series","num_parallel","pack_cooling","interconnect_res")
MAX_PACK_CELLS = 8
IMPORTED_PACK_OPTIONS = ("pack_balancing", "pack_heat_transfer", "pack_initial_temperature_c",
                         "pack_interconnect_heating")
