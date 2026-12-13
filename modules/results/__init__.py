"""Compatibility exports loaded on demand; domain imports stay lightweight."""
from importlib import import_module

_EXPORTS = {'create_results_section': ('results_ui', 'create_results_section'),
 'create_results_accordion': ('results_ui', 'create_results_accordion'),
 'get_selected_variables': ('results_ui', 'get_selected_variables'),
 'validate_results_selection': ('results_ui', 'validate_results_selection'),
 'export_results_to_csv': ('results_ui', 'export_results_to_csv'),
 'create_results_status_message': ('results_ui', 'create_results_status_message'),
 'create_results_summary': ('results_ui', 'create_results_summary'),
 'create_history_solutions_list': ('results_ui', 'create_history_solutions_list'),
 'AIReportGenerator': ('export_report', 'AIReportGenerator'),
 'create_report_generator': ('export_report', 'create_report_generator'),
 'ResultsComparator': ('compare_results', 'ResultsComparator'),
 'create_results_comparator': ('compare_results', 'create_results_comparator'),
 'ComparisonType': ('compare_results', 'ComparisonType'),
 'DataFormat': ('compare_results', 'DataFormat'),
 'create_comparison_results_display': ('modals', 'create_comparison_results_display'),
 'solution_history': ('solution_history', 'solution_history')}
__all__ = ['AIReportGenerator',
 'create_report_generator',
 'ResultsComparator',
 'create_results_comparator',
 'ComparisonType',
 'DataFormat']

# Session proxy must remain distinct from the identically named submodule.
from .solution_history import solution_history


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f"{__name__} has no attribute {name!r}")
    module, attribute = _EXPORTS[name]
    value = getattr(import_module("." + module, __name__), attribute)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_EXPORTS))
