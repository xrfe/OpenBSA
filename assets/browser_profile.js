// Opt-in local measurements. No message text, parameters, URLs or credentials
// are recorded or transmitted. Normal application sessions run no profiler timer.
(function () {
    if (new URLSearchParams(location.search).get('profile_ui') !== '1') return;
    const start = performance.now();
    const supported = window.PerformanceObserver && PerformanceObserver.supportedEntryTypes || [];
    const metrics = {scope:'Browser profiling session; timing varies with machine load',
        callbacks:0, callback_transfer_bytes:0, callback_body_bytes:0,
        long_tasks:supported.includes('longtask')?0:null, max_long_task_ms:null,
        handler_to_next_frame_samples:[], max_handler_to_next_frame_ms:null};
    let output;
    function publish() {
        if (!document.body) return;
        if (!output) {
            output=document.createElement('output'); output.id='browser_performance_readout';
            output.className='visually-hidden'; output.setAttribute('aria-live','off');
            document.body.appendChild(output);
        }
        metrics.elapsed_seconds=(performance.now()-start)/1000;
        metrics.js_heap_used_bytes=performance.memory?performance.memory.usedJSHeapSize:null;
        metrics.viewport={width:innerWidth,height:innerHeight};
        output.textContent=JSON.stringify(metrics);
    }
    if (supported.includes('resource')) new PerformanceObserver(function (list) {
        list.getEntries().forEach(function (entry) {
            if (new URL(entry.name,location.href).pathname==='/_dash-update-component') {
                metrics.callbacks++; metrics.callback_transfer_bytes+=entry.transferSize;
                metrics.callback_body_bytes+=entry.encodedBodySize;
            }
        }); publish();
    }).observe({type:'resource',buffered:true});
    if (supported.includes('longtask')) new PerformanceObserver(function (list) {
        list.getEntries().forEach(function (entry) {
            metrics.long_tasks++; metrics.max_long_task_ms=Math.max(metrics.max_long_task_ms||0,entry.duration);
        }); publish();
    }).observe({type:'longtask',buffered:true});
    function nextFrame() {
        const time=performance.now();
        requestAnimationFrame(function () {
            const duration=performance.now()-time;
            metrics.max_handler_to_next_frame_ms=Math.max(metrics.max_handler_to_next_frame_ms||0,duration);
            metrics.handler_to_next_frame_samples.push(duration);
            metrics.handler_to_next_frame_samples=metrics.handler_to_next_frame_samples.slice(-256);
            publish();
        });
    }
    document.addEventListener('pointerdown',nextFrame,{capture:true,passive:true});
    document.addEventListener('keydown',nextFrame,{capture:true,passive:true});
    setInterval(publish,1000);
    publish();
}());
