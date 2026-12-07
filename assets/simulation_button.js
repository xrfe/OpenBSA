// Preserve the original double-click-to-cancel gesture. The server resolves
// the active session-owned worker; browser text is never used as a job ID.
document.addEventListener('dblclick', function (event) {
    const button = event.target.closest && event.target.closest('#run_btn');
    if (button && !button.disabled && /Running|Queued|Cancelling/.test(button.textContent)) {
        window.dash_clientside.set_props('simulation_cancel_request', {data: Date.now()});
    }
});
document.addEventListener('keydown', function (event) {
    const button = event.target.closest && event.target.closest('#run_btn');
    if (button && !button.disabled && /Running|Queued|Cancelling/.test(button.textContent) &&
        ['Enter', ' ', 'Escape'].includes(event.key)) {
        event.preventDefault();
        window.dash_clientside.set_props('simulation_cancel_request', {data: Date.now()});
    }
});
