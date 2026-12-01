import { chromium } from 'playwright';
const b = await chromium.launch(); const page = await b.newPage();
await page.addInitScript(() => {
  const mk = (name, lang, uri) => ({ name, lang, voiceURI: uri || name, localService: true, default: false });
  const vs = [mk('Samantha', 'en-US', 'com.apple.voice.compact.en-US.Samantha'), mk('Bubbles', 'en-US', 'com.apple.speech.synthesis.voice.Bubbles'), mk('泡泡', 'en-US', 'com.apple.speech.synthesis.voice.Bubbles'), mk('超級巨星', 'en-US', 'com.apple.speech.synthesis.voice.Superstar'), mk('Eddy (English (US))', 'en-US', 'com.apple.eloquence.en-US.Eddy'), mk('Daniel', 'en-GB', 'com.apple.voice.compact.en-GB.Daniel'), mk('Karen', 'en-AU'), mk('Albert', 'en-US', 'com.apple.speech.synthesis.voice.Albert'), mk('Albert', 'en-US', 'com.apple.voice.novelty.Albert'), mk('Samantha (加強版)', 'en-US', 'com.apple.voice.enhanced.en-US.Samantha'), mk('Grandpa (英文（美國）)', 'en-US', 'com.apple.eloquence.en-US.Grandpa'), mk('Zarvox', 'en-US', 'com.apple.speech.synthesis.voice.Zarvox'), mk('Microsoft Aria Online (Natural)', 'en-US', 'Microsoft Aria Online (Natural) - English (United States)')];
  window.speechSynthesis.getVoices = () => vs;
});
await page.goto('http://127.0.0.1:8807/index.html');
await page.waitForTimeout(1500);
console.log(await page.evaluate(async () => (await import('/ui.js')).englishVoices().map((v) => v.name).join(', ')));
await b.close();
