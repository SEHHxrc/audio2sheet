import music21

from backend.app.plugins.implementations.piano2violin import PianoToViolinAdapter


def test_violin_adapter_keeps_range_and_omits_unfixable_outlier():
    score = music21.stream.Score()
    part = music21.stream.Part()
    for pitches in (["C3", "E3", "G3"], ["D3", "F3", "A3"], ["C9"]):
        chord = music21.chord.Chord(pitches)
        chord.duration.quarterLength = 1
        part.append(chord)
    score.insert(0, part)

    result = PianoToViolinAdapter().adapt(score, max_leap=12)
    midi_notes = [note.pitch.midi for note in result.flatten().notes]

    assert midi_notes
    assert all(55 <= midi <= 100 for midi in midi_notes)
    assert all(abs(b - a) <= 12 for a, b in zip(midi_notes, midi_notes[1:]))
    assert len(midi_notes) == 2


def test_shared_chord_tone_does_not_flatten_the_melody():
    score = music21.stream.Score()
    part = music21.stream.Part()
    for pitches in (["C4", "E4", "G4"], ["C4", "F4", "A4"], ["C4", "G4", "B4"]):
        part.append(music21.chord.Chord(pitches, quarterLength=1))
    score.insert(0, part)

    result = PianoToViolinAdapter().adapt(score)
    midi_notes = [note.pitch.midi for note in result.flatten().notes]
    assert len(midi_notes) == 3
    assert len(set(midi_notes)) == 3
    assert [midi % 12 for midi in midi_notes] == [7, 9, 11]


def test_sustained_soprano_is_not_repeated_for_each_accompaniment_change():
    score = music21.stream.Score()
    melody = music21.stream.Part()
    melody.insert(0, music21.note.Note("G5", quarterLength=4))
    accompaniment = music21.stream.Part()
    for offset, pitch in enumerate(("C3", "D3", "E3", "F3")):
        accompaniment.insert(offset, music21.note.Note(pitch, quarterLength=1))
    score.insert(0, melody)
    score.insert(0, accompaniment)

    result = PianoToViolinAdapter().adapt(score)
    notes = list(result.flatten().notes)

    assert len(notes) == 1
    assert notes[0].pitch.name == "G"
    assert float(notes[0].duration.quarterLength) == 4.0


def test_distinct_source_pitches_never_collapse_after_range_mapping():
    adapter = PianoToViolinAdapter()
    melody = [
        adapter._onset_groups(_single_note_score(pitch))[0][0]
        for pitch in ("C2", "D2", "E2", "F2", "G2")
    ]
    melody = [
        type(event)(float(index), event.midi, 1.0, event.velocity, 0, 1)
        for index, event in enumerate(melody)
    ]
    mapped = adapter._map_range(melody, auto_transpose=True, max_leap=19)

    for (source_a, target_a), (source_b, target_b) in zip(mapped, mapped[1:]):
        assert source_a.midi == source_b.midi or target_a != target_b


def test_near_simultaneous_transcription_onsets_form_one_chord():
    score = music21.stream.Score()
    part = music21.stream.Part()
    for offset, pitch in ((0.0, "C4"), (0.025, "E4"), (0.06, "G4")):
        part.insert(offset, music21.note.Note(pitch, quarterLength=1))
    score.insert(0, part)

    groups = PianoToViolinAdapter()._onset_groups(score)

    assert len(groups) == 1
    assert [candidate.midi for candidate in groups[0]] == [67, 64, 60]


def _single_note_score(pitch):
    score = music21.stream.Score()
    part = music21.stream.Part()
    part.append(music21.note.Note(pitch, quarterLength=1))
    score.insert(0, part)
    return score
