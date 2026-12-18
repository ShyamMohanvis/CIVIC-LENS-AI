import { useState } from 'react';
import axios from 'axios';
import { Button } from '@/components/ui/button';

export default function RepairReview({ complaints, refresh }) {
    const [busy, setBusy] = useState(false);
    const [message, setMessage] = useState('');
    const pending = complaints.filter(c => c.status === 'resolved' && c.requiresManualReview &&
        !c.resolutionVerified && c.resolutionImage && c.resolvedAt);

    async function decide(ticket, decision) {
        setBusy(true);
        try {
            const { data } = await axios.patch('/api/complaints/' + ticket._id + '/inspection', {
                decision, resolvedAt: ticket.resolvedAt
            });
            setMessage(data.message);
        } catch (error) {
            setMessage(error.response?.data?.error || 'Inspection not saved. Refresh and try again.');
        } finally {
            await refresh();
            setBusy(false);
        }
    }
    if (!pending.length && !message) return null;
    return <section className="rounded-xl bg-white p-5 shadow-sm mb-6">
        <h2 className="font-semibold text-lg">Repair inspections</h2>
        {message && <p role="status">{message}</p>}
        {pending.map(ticket => <details key={ticket._id} className="border-t py-3 mt-2">
            <summary className="cursor-pointer">Inspect CL-{ticket._id.slice(-8).toUpperCase()} · {ticket.category}</summary>
            <div className="grid gap-3 sm:grid-cols-2 my-3">
                {[[ticket.imageUrl,'Original report'],[ticket.resolutionImage,'Repair evidence']].map(([src,label]) =>
                    <figure key={label}><figcaption>{label}</figcaption>
                        {src?.startsWith('data:image/') ? <img className="w-full max-h-80 object-contain" src={src} alt={label}/> : 'Photo unavailable'}
                    </figure>)}
            </div>
            <p className="mb-3">Approve only if the evidence shows the reported issue has been fixed.</p>
            <div className="flex flex-wrap gap-2">
                <Button disabled={busy} onClick={() => decide(ticket,'approve')}>Approve repair</Button>
                <Button disabled={busy} variant="outline" onClick={() => decide(ticket,'return')}>Return to operator</Button>
            </div>
        </details>)}
    </section>;
}
