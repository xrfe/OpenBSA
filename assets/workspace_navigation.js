// Compact navigation is only displayed by the small-screen media query.
document.addEventListener('click', function (event) {
    const button = event.target.closest && event.target.closest('.compact-navigation button');
    if (!button) return;
    const pane = {'compact-config':'config','compact-results':'results','compact-ai':'ai'}[button.id];
    if (!pane) return;
    window.dash_clientside.set_props('app-shell', {className:'compact-'+pane});
    document.querySelectorAll('.compact-navigation button').forEach(item => item.setAttribute('aria-pressed',String(item===button)));
    requestAnimationFrame(function () {
        const target = document.querySelector(pane==='ai'?'#chat_input':pane==='config'?'#main-accordion button':'#graph-main-title');
        if (target) target.focus();
        window.dispatchEvent(new Event('resize'));
    });
});
// Suspend active timers in a hidden tab. A foreground probe reconciles jobs;
// the server immediately disables the timer again if no job is active.
document.addEventListener('visibilitychange', function () {
    window.dash_clientside.set_props('simulation_job_poll',{disabled:document.hidden});
    const chat = document.querySelector('#chat_send_btn');
    window.dash_clientside.set_props('stream_interval',{disabled:document.hidden || !chat || chat.textContent!=='Stop'});
});
