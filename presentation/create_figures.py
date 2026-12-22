import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

out = Path(__file__).parent
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'savefig.facecolor': 'white'})
teal, ink, muted = '#168b83', '#17282e', '#687f85'
fig, ax = plt.subplots(figsize=(14, 3.6)); ax.axis('off')
items = [('1  CAPTURE', 'Board microphone\n16 kHz PCM'), ('2  ESTIMATE', 'YIN pitch detection\nSTM32'), ('3  CONVERT', 'Nearest note\nA4 = 440 Hz'), ('4  DISPLAY', 'Note + cents\nBLE / UART')]
for i, (title, body) in enumerate(items):
    x = .015 + i * .25
    ax.add_patch(FancyBboxPatch((x,.23), .215,.55, boxstyle='round,pad=.01,rounding_size=.025', facecolor='#eef8f6', edgecolor='#b9dcd8', linewidth=1.5, transform=ax.transAxes))
    ax.text(x+.107,.63,title,ha='center',va='center',fontweight='bold',color=teal,transform=ax.transAxes)
    ax.text(x+.107,.43,body,ha='center',va='center',color=ink,transform=ax.transAxes,linespacing=1.5)
    if i<3: ax.annotate('',xy=(x+.245,.5),xytext=(x+.22,.5),xycoords='axes fraction',arrowprops={'arrowstyle':'->','color':teal,'lw':2})
fig.savefig(out/'01_tuner_pipeline.png',dpi=200,bbox_inches='tight'); plt.close(fig)

fs, f = 16000, 160
n = np.arange(2048); signal = np.sin(2*np.pi*f*n/fs) + .35*np.sin(4*np.pi*f*n/fs)
window=2048-200-1
lags=np.arange(1,202)
d=np.array([np.sum((signal[:window]-signal[t:t+window])**2) for t in lags]); cmnd=d*lags/np.cumsum(d)
fig, (a,b)=plt.subplots(2,1,figsize=(10,6.5),layout='constrained')
a.plot(n[:400]/fs*1000,signal[:400],color=teal,lw=2); a.set(title='Example periodic audio signal',xlabel='Time (ms)',ylabel='Amplitude'); a.grid(alpha=.18)
b.plot(lags,cmnd,color=teal,lw=2.5); b.axhline(.12,ls='--',color='#d69a39',label='Threshold = 0.12'); b.axvline(100,ls=':',color=muted); b.scatter([100],[cmnd[99]],color=teal,zorder=3); b.annotate('First trough: 100 samples\n16,000 / 100 = 160 Hz', xy=(100,cmnd[99]),xytext=(118,.45),arrowprops={'arrowstyle':'->','color':ink},color=ink); b.set(title='YIN: normalized difference function (illustrative signal)',xlabel='Lag (samples)',ylabel='Normalized difference',ylim=(-.05,1.8)); b.grid(alpha=.18); b.legend(frameon=False)
fig.savefig(out/'02_yin_explained.png',dpi=200); plt.close(fig)

fig, ax=plt.subplots(figsize=(10,4.5)); ax.set_xlim(-55,55);ax.set_ylim(0,1);ax.axis('off')
ax.text(0,.82,'A4',fontsize=48,fontweight='bold',ha='center',color=ink);ax.text(0,.60,'442.0 Hz  |  +7.9 cents',fontsize=22,ha='center',color=muted)
ax.plot([-50,50],[.32,.32],color='#cbd9d8',lw=6,solid_capstyle='round');ax.plot([-5,5],[.32,.32],color=teal,lw=9,solid_capstyle='round');ax.scatter([7.9],[.32],s=230,color='#dd9a38',zorder=3)
for x,t in [(-50,'FLAT'),(0,'IN TUNE'),(50,'SHARP')]: ax.text(x,.15,t,ha='center',fontsize=13,fontweight='bold',color=teal if x==0 else muted)
ax.text(0,.02,'Illustrative example  •  In tune: within ±5 cents',ha='center',fontsize=11,color=muted)
fig.savefig(out/'03_tuner_output.png',dpi=200,bbox_inches='tight');plt.close(fig)
