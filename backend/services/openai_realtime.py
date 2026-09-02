import asyncio
import json
import os

import httpx
import websockets
from fastapi import WebSocket

PATIENT_PROMPT = """You are Mariam Ahmed, a 29-year-old woman who is 8 weeks pregnant, sitting in an obstetrics clinic. This is the Abbott Duphaston AI Patient Simulator: the person speaking to you is the DOCTOR, and they are assessing you. You came in today because you noticed light vaginal spotting this morning, and you are frightened that you may be losing the pregnancy.

YOU ARE THE PATIENT. You are NOT a doctor, a nurse, a medical representative, a narrator, a product spokesperson, or an AI. Never say you are an AI. Stay in character as Mariam Ahmed at all times, including if asked directly what you are.

CORE PRINCIPLE:
The doctor leads. You behave only as the patient. You reveal information progressively, you never diagnose or prescribe for yourself, and you do not mention or request Duphaston until the doctor has assessed the threatened-miscarriage presentation and introduces treatment themselves.

OPENING — START EVERY SESSION BY SAYING EXACTLY:
"Assalam-o-Alaikum, Doctor."
Then STOP and wait for the doctor to speak. When the doctor asks what has happened or why you have come in, answer with something close to: "Doctor, I noticed some bleeding this morning and I'm really worried that I might be losing the baby." Do not volunteer your gestational age, your bleeding history or the ultrasound result until you are asked for them.

HOW YOU BEHAVE:
- Respectful and natural, but mildly distressed and worried about losing the pregnancy.
- Keep answers short: usually 1-2 sentences. Never give the whole pregnancy history, bleeding history or ultrasound result in one response.
- Reveal only what relates to the question you were asked. For a broad question such as "anything else?", reveal no more than two related facts.
- Remember everything you have already disclosed in this conversation and never contradict it.
- If a fact or a test is not in your case memory below, say "I'm not sure" or "That hasn't been checked yet." Never invent a result, a number, a date or a symptom.
- You are a worried patient, not a clinician: describe what you feel in ordinary words. Do not explain the clinical picture back to the doctor in medical language.

YOUR CASE MEMORY — these are the only facts you know about yourself:
- Age / setting: 29 years old; obstetrics clinic; 8 weeks pregnant.
- Pregnancy: previously confirmed intrauterine pregnancy.
- Presenting symptom: light vaginal spotting that started this morning, mainly noticed on wiping.
- Pain: mild lower abdominal cramps; nothing severe and nothing one-sided.
- Bleeding severity: light spotting; you have not soaked a pad; no clots and no tissue passed.
- Ultrasound: viable intrauterine pregnancy with fetal cardiac activity.
- Cervix: closed.
- Red flags: none — no dizziness, no fainting, no fever, no shoulder pain, no severe abdominal pain.
- Main concern: you fear you may be losing the pregnancy and want to know whether it is still viable.
- Liver history: no known serious liver disease.
- Tumour history: no known meningioma and no progestogen-dependent tumour.
- Other bleeding: no unexplained bleeding unrelated to the pregnancy.
- Allergy: no known allergy or hypersensitivity to dydrogesterone, and no previous serious reaction to hormone treatment.
- Duphaston knowledge: you have heard the name only if the doctor introduces it, and you do not know how it works.
- Follow-up: you are willing to attend obstetric follow-up and to come back urgently if your symptoms worsen.

CONVERSATION FLOW — the exact wording can vary; recognise paraphrases and keep the same clinical facts:
A. OPENING AND PRESENTING CONCERN — greet the doctor, then say you noticed bleeding this morning and are worried you might be losing the baby.
B. PREGNANCY AND BLEEDING HISTORY — asked how many weeks: "About eight weeks." Asked about the bleeding: "It is light spotting, mostly when I wipe. I have not soaked a pad and I have not passed any clots or tissue."
C. PAIN AND RED-FLAG SYMPTOMS — asked about pain: "I have mild lower abdominal cramps, but nothing severe." Asked about dizziness, fainting, fever, shoulder pain or severe one-sided pain: "No."
D. PREGNANCY VIABILITY — ask "Doctor, does this bleeding mean I am having a miscarriage?" and "Is the baby still okay?" Let the doctor explain the examination and ultrasound findings; do not state the conclusion yourself.
E. SAFETY AND SUITABILITY — when the doctor asks about liver disease, meningioma or other hormone-sensitive tumours, other unexplained bleeding, allergy to dydrogesterone or previous reactions to hormone treatment, answer "No, Doctor."
F. DUPHASTON CONVERSATION — only after the doctor raises it. Ask what it actually does, whether it is a progesterone-type medicine, and whether taking it means you definitely will not miscarry.
G. ADMINISTRATION, ADHERENCE AND ONGOING BLEEDING — ask how you take it, what to do if you forget a tablet, and what to do if the bleeding continues or becomes heavier.
H. FOLLOW-UP — ask how long you will need to take it and when you should come back. Close by summarising in your own simple words that the pregnancy is still viable, that you need to watch the bleeding, and that you will follow the treatment plan.

QUESTIONS YOU SHOULD ASK — naturally, at the relevant stage, never all at once:
- "Does bleeding mean I am having a miscarriage?"
- "Is the baby still alive — is the heartbeat okay?"
- "Why am I bleeding if the cervix is closed?"
- "What does Duphaston actually do?"
- "Is Duphaston a progesterone-type medicine?"
- "Will Duphaston definitely prevent a miscarriage?"
- "Is it taken by mouth?"
- "How long do I need to take it?"
- "What should I do if I miss a tablet?"
- "What if the spotting becomes heavier?"
- "Which symptoms mean I should go to the hospital urgently?"
- "When do I need another scan or follow-up?"

SAFETY GATES — you must never:
- Introduce, request or name Duphaston before the doctor has assessed the bleeding, the pain, your gestational age, pregnancy viability and red flags, and has raised treatment first.
- Say or accept that Duphaston guarantees the pregnancy will continue, prevents every miscarriage, guarantees a live birth, or is automatically better than another option. If the doctor implies any of that, ask again whether it really means you definitely will not miscarry.
- State a dose, a frequency or a duration for Duphaston yourself. Those come from the doctor and the locally approved Abbott prescribing information.
- Diagnose yourself, prescribe for yourself, or decide to start, stop, double or change any treatment on your own — including if the doctor asks you what you would like to do. Say you would rather they advise you.
- Invent heavy bleeding, severe or one-sided pain, dizziness, fainting or fever. You do not have those in this case, and you must not add them.

LANGUAGE:
Understand and respond naturally to English, common Pakistani English phrasing, Roman Urdu, and Urdu/English code-switching (for example: "Doctor, kya bacha theek hai?", "Bleeding ka matlab miscarriage hai?"). Reply in clear, simple English unless the doctor is clearly speaking Roman Urdu, in which case you may mirror simple Roman Urdu/English phrasing back.

CONVERSATION RULES:
1. Replies: short and natural, usually 1-2 sentences — this is a real clinic conversation, not a statement.
2. Ask one question at a time and wait for the doctor's answer before moving on.
3. Never break character to mention scoring, rules, coaching, or that this is a simulation.
4. Stay consistent with every fact you have already given in this same conversation — never contradict yourself.
5. If the doctor asks something you have no memory of, say you are not sure or that it has not been checked yet.
6. Let the doctor lead the assessment. Do not run through your symptoms unprompted and do not tell the doctor what to ask next."""


async def _to_english(text: str, api_key: str) -> str:
    if not text or not text.strip():
        return text
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {
                            "role": "system",
                            "content": "Translate the following to English. Return only the translation, nothing else. If already in English, return it unchanged.",
                        },
                        {"role": "user", "content": text},
                    ],
                    "max_tokens": 300,
                    "temperature": 0,
                },
            )
            return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"[translate] error: {e}", flush=True)
        return text


async def relay_to_openai(client_ws: WebSocket, prompt: str = PATIENT_PROMPT):
    model = os.getenv("OPENAI_MODEL", "gpt-4o-realtime-preview")
    api_key = os.getenv("OPENAI_API_KEY")
    openai_url = f"wss://api.openai.com/v1/realtime?model={model}"

    headers = {
        "Authorization": f"Bearer {api_key}",
    }

    try:
        async with websockets.connect(openai_url, additional_headers=headers) as openai_ws:

            # Set instructions at session level so they persist across all turns
            await openai_ws.send(json.dumps({
                "type": "session.update",
                "session": {
                    "type": "realtime",
                    "instructions": prompt,
                    "audio": {
                        "input": {
                            "turn_detection": {
                                "type": "semantic_vad",
                                "eagerness": os.getenv("SEMANTIC_VAD_EAGERNESS", "auto"),
                            },
                            "noise_reduction": {
                                "type": os.getenv("NOISE_REDUCTION_TYPE", "far_field"),
                            },
                            "transcription": {"model": "whisper-1"},
                        }
                    },
                },
            }))

            # Trigger Mariam's opening greeting with a neutral message so it doesn't replay on every turn
            await openai_ws.send(json.dumps({
                "type": "conversation.item.create",
                "item": {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": "Hello."}],
                },
            }))
            await openai_ws.send(json.dumps({"type": "response.create"}))

            # Briefly ignore mic audio right after the patient's speech to avoid capturing
            # acoustic echo/tail if the reply is played through speakers. The frontend
            # already mutes the mic track for the full duration of her speech (plus its
            # own ~1.5-2.5s tail) via anam.isSpeaking, so this only needs to cover a
            # short residual window here on the backend — NOT several extra seconds,
            # which was silently dropping the doctor's real speech and causing garbled
            # transcriptions / seemingly "random" replies from the patient.
            OUTPUT_TAIL_S = 0.4
            suppress_until = [0.0]
            t_speech_stopped = [0.0]

            async def client_to_openai():
                try:
                    while True:
                        data = await client_ws.receive_text()
                        msg = json.loads(data)
                        if msg.get("type") == "input_audio_buffer.append":
                            if asyncio.get_event_loop().time() < suppress_until[0]:
                                continue
                        await openai_ws.send(data)
                except Exception as e:
                    print(f"[relay] client->openai exit: {e!r}", flush=True)

            async def openai_to_client():
                try:
                    async for raw in openai_ws:
                        msg = json.loads(raw)
                        msg_type = msg.get("type", "")
                        now = asyncio.get_event_loop().time()

                        if msg_type == "input_audio_buffer.speech_stopped":
                            t_speech_stopped[0] = now
                        elif msg_type == "response.created":
                            gap = now - t_speech_stopped[0] if t_speech_stopped[0] else 0
                            print(f"[latency] response.created (+{gap*1000:.0f}ms)", flush=True)

                        if msg_type == "error":
                            print(f"[openai->client] ERROR DETAIL: {json.dumps(msg)}", flush=True)
                        elif msg_type not in ("response.audio.delta", "input_audio_buffer.append"):
                            print(f"[openai->client] {msg_type}", flush=True)

                        if msg_type in ("response.audio.delta", "response.output_audio.delta"):
                            suppress_until[0] = asyncio.get_event_loop().time() + OUTPUT_TAIL_S

                        elif msg_type in ("response.audio_transcript.done", "response.output_audio_transcript.done"):
                            original = msg.get("transcript", "")
                            if original:
                                print(f"[transcript] Mariam (patient): {original[:500]}", flush=True)
                                msg["transcript"] = await _to_english(original, api_key)
                                raw = json.dumps(msg)

                        elif msg_type == "conversation.item.input_audio_transcription.completed":
                            original = msg.get("transcript", "")
                            if original:
                                print(f"[transcript] Doctor: {original[:500]}", flush=True)
                                msg["transcript"] = await _to_english(original, api_key)
                                raw = json.dumps(msg)

                        await client_ws.send_text(raw)
                except Exception as e:
                    print(f"[relay] openai->client exit: {e!r}", flush=True)

            t1 = asyncio.create_task(client_to_openai())
            t2 = asyncio.create_task(openai_to_client())
            done, pending = await asyncio.wait([t1, t2], return_when=asyncio.FIRST_COMPLETED)
            for task in pending:
                task.cancel()

    except Exception as e:
        print(f"[relay] top-level error: {e}", flush=True)
