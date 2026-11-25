(function(){
    function initMatching(){
        const form = document.getElementById('match-form');
        if(!form) return;
        form.addEventListener('submit', async e=>{
            e.preventDefault();
            const data = {
                material: form.material.value,
                quantity: parseInt(form.quantity.value),
                condition: form.condition.value,
                requester_site_id: form.requester_site_id ? parseInt(form.requester_site_id.value) : null,
                lat: form.lat ? parseFloat(form.lat.value) : null,
                lon: form.lon ? parseFloat(form.lon.value) : null,
            };
            const resp = await fetch('/api/match', {
                method: 'POST',
                headers: {'Content-Type':'application/json'},
                body: JSON.stringify(data)
            });
            const result = await resp.json();
            const resultsDiv = document.getElementById('results');
            const planList = document.getElementById('plan-list');
            const singleFit = document.getElementById('single-fit');
            if(!resultsDiv) return;
            planList.innerHTML='';
            if(Array.isArray(result.plans)){
                result.plans.forEach(p=>{
                    const li=document.createElement('li');
                    li.textContent=p.summary;
                    planList.appendChild(li);
                });
            }
            singleFit.textContent = result.single_fit ? JSON.stringify(result.single_fit) : 'none';
            resultsDiv.style.display='block';
        });
    }
    document.addEventListener('DOMContentLoaded', initMatching);
})();

