import os
import sys
import argparse
import xml.etree.ElementTree as ET
from xml.dom import minidom
from rapidfuzz import fuzz

def to_fcpx_time(seconds, denominator=60000):
    if seconds == 0: return "0s"
    numerator = int(round(seconds * denominator))
    return f"{numerator}/{denominator}s"

def generate_fcpxml(segments, media_path, output_path, frame_rate="30"):
    file_name = os.path.basename(media_path)
    media_url = f"file://{os.path.abspath(media_path)}"
    
    fcpxml = ET.Element("fcpxml", version="1.10")
    resources = ET.SubElement(fcpxml, "resources")
    ET.SubElement(resources, "format", id="r1", name=f"FFVideoFormat1080p{frame_rate}")
    ET.SubElement(resources, "asset", id="r2", name=file_name, src=media_url, hasVideo="1", hasAudio="1")

    library = ET.SubElement(fcpxml, "library")
    event = ET.SubElement(library, "event", name="Auto-Cut Results")
    project = ET.SubElement(event, "project", name=f"Cuts for {file_name}")
    
    sequence = ET.SubElement(project, "sequence", format="r1", tcStart="0s")
    spine = ET.SubElement(sequence, "spine")

    current_offset = 0.0
    for i, seg in enumerate(segments):
        start, end = seg["start"], seg["end"]
        duration = end - start
        text = seg.get("text", f"Segment {i+1}").strip()

        clip = ET.SubElement(spine, "asset-clip", ref="r2", offset=to_fcpx_time(current_offset),
                              name=f"[{i+1}] {text[:30]}", start=to_fcpx_time(start),
                              duration=to_fcpx_time(duration), role="dialogue")
        ET.SubElement(clip, "marker", start=to_fcpx_time(start), duration="1/600s", value=text)
        current_offset += duration

    xml_str = minidom.parseString(ET.tostring(fcpxml)).toprettyxml(indent="  ")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(xml_str)
    print(f"✅ Generated FCPXML: {output_path}")

def transcribe_locally(media_path, model_size="base"):
    import whisper
    print(f"Loading local Whisper model ({model_size})...")
    model = whisper.load_model(model_size)
    print(f"Transcribing {media_path} locally (this may take a few minutes)...")
    result = model.transcribe(media_path, verbose=False, word_timestamps=True)
    
    # Flatten word timestamps into the format we need
    all_words = []
    for segment in result['segments']:
        for word in segment.get('words', []):
            all_words.append({'word': word['word'], 'start': word['start'], 'end': word['end']})
    return all_words

def transcribe_with_api(media_path):
    from openai import OpenAI
    client = OpenAI()
    print(f"Transcribing {media_path} via OpenAI API...")
    with open(media_path, "rb") as f:
        transcript = client.audio.transcriptions.create(model="whisper-1", file=f, response_format="verbose_json", timestamp_granularities=["word"])
    return transcript.words

def find_matches(source_words, target_text):
    source_text_list = [w['word'].lower().strip() for w in source_words]
    target_text = target_text.replace("\n", " ").replace("\r", " ")
    for punc in ".!?;": target_text = target_text.replace(punc, "|")
    phrases = [p.strip() for p in target_text.split("|") if len(p.strip()) > 5]
    
    matched_segments, last_idx = [], 0
    for phrase in phrases:
        phrase_words = phrase.lower().split()
        phrase_len = len(phrase_words)
        best_score, best_match = 0, None
        
        search_start = max(0, last_idx - 10)
        search_end = min(len(source_words), last_idx + 250)
        
        for i in range(search_start, search_end - phrase_len + 1):
            window = " ".join(source_text_list[i : i + phrase_len])
            score = fuzz.ratio(phrase.lower(), window)
            if score > best_score and score > 75:
                best_score, best_match = score, (i, i + phrase_len)
        
        if best_match:
            start_idx, end_idx = best_match
            matched_segments.append({"start": source_words[start_idx]["start"], "end": source_words[end_idx-1]["end"], "text": phrase})
            last_idx = end_idx
    return matched_segments

def main():
    parser = argparse.ArgumentParser(description="FCP-Auto-Cut: Local or API-based editing.")
    parser.add_argument("--input", required=True, help="Path to video/audio file.")
    parser.add_argument("--text", help="Path to script/text file.")
    parser.add_argument("--local", action="store_true", help="Run transcription locally (no API key needed).")
    parser.add_argument("--model", default="base", help="Whisper model size: tiny, base, small, medium, large.")
    parser.add_argument("--output", default="cut_timeline.fcpxml", help="Output file path.")
    
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: {args.input} not found."); sys.exit(1)

    if args.local:
        words = transcribe_locally(args.input, args.model)
    else:
        words = transcribe_with_api(args.input)

    if args.text:
        with open(args.text, "r") as f: target_script = f.read()
        print(f"Matching script against {len(words)} words...")
        segments = find_matches(words, target_script)
    else:
        # If no text provided, just keep everything that isn't a long silence (Jumpcut)
        print("No script provided. Defaulting to Jumpcut mode (removing silences)...")
        segments = [] # Logic for silence removal could be added here
        # (Simplified: just export the whole thing or chunks)

    if not segments:
        print("No segments found."); sys.exit(1)
    
    generate_fcpxml(segments, args.input, args.output)
    print("\nSuccess! Import the .fcpxml file into Final Cut Pro.")

if __name__ == "__main__":
    main()
