// Text-to-speech for Persian/Arabic capable browsers (Web Speech API)
(function(){
  const btn = document.getElementById('ttsBtn');
  if(!btn) return;

  const synth = window.speechSynthesis;
  if(!synth){
    btn.style.display = 'none';
    return;
  }

  function pickVoice(){
    const voices = synth.getVoices ? synth.getVoices() : [];
    // Prefer fa-IR, then ar-*, then anything.
    return voices.find(v => (v.lang||'').toLowerCase().startsWith('fa')) ||
           voices.find(v => (v.lang||'').toLowerCase().startsWith('ar')) ||
           voices[0];
  }

  function getText(){
    // Grab article paragraphs
    const paras = Array.from(document.querySelectorAll('.detail-body p')).map(p => p.textContent.trim()).filter(Boolean);
    return paras.join(' . ');
  }

  let speaking = false;

  function stop(){
    synth.cancel();
    speaking = false;
    btn.textContent = '🔊 خواندن';
    btn.classList.remove('is-on');
  }

  btn.addEventListener('click', () => {
    if(speaking){
      stop();
      return;
    }
    const text = getText();
    if(!text){
      btn.textContent = 'متن نیست';
      setTimeout(()=> btn.textContent = '🔊 خواندن', 1200);
      return;
    }

    const u = new SpeechSynthesisUtterance(text);
    const voice = pickVoice();
    if(voice) u.voice = voice;
    u.rate = document.body.classList.contains('hype') ? 1.05 : 0.98;
    u.pitch = 1;
    u.onend = stop;
    u.onerror = stop;

    synth.cancel();
    synth.speak(u);
    speaking = true;
    btn.textContent = '⏹ توقف';
    btn.classList.add('is-on');
  });

  // some browsers load voices async
  if(synth.onvoiceschanged !== undefined){
    synth.onvoiceschanged = () => pickVoice();
  }
})();
