// poll.js – poll /api/changes every 5 seconds and emit a custom event
export function startPolling(){
    setInterval(async()=>{
        try{
            const resp = await fetch('/api/changes');
            if(!resp.ok) return;
            const data = await resp.json();
            // dispatch a custom event with the changes (may be empty)
            window.dispatchEvent(new CustomEvent('buildbridge-changes', {detail: data}));
        }catch(e){
            console.error('Polling error', e);
        }
    }, 5000);
}
