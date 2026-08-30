# -*- coding: utf-8 -*-
import copy
from dataclasses import dataclass

import music21

from backend.app.plugins.base import PolyToMonoAdapter


@dataclass(frozen=True)
class MelodyCandidate:
    offset: float
    midi: int
    duration: float
    velocity: int
    rank: int = 0
    group_size: int = 1


class PianoToViolinAdapter(PolyToMonoAdapter):
    plugin_id = "piano2violin"
    source_instrument = "piano"
    target_instrument = "violin"
    MIN_MIDI = 55  # G3
    MAX_MIDI = 100  # E7

    @staticmethod
    def _velocity(element) -> int:
        value = getattr(getattr(element, "volume", None), "velocity", None)
        return int(value) if value is not None else 64

    def _onset_groups(self, score: music21.stream.Score) -> list[list[MelodyCandidate]]:
        """Group only real note onsets; unlike chordify, sustained notes are not re-sliced."""
        raw_onsets: dict[float, dict[int, tuple[float, int]]] = {}
        for element in score.flatten().notes:
            offset = round(float(element.offset), 5)
            duration = max(float(element.duration.quarterLength), 0.0625)
            velocity = self._velocity(element)
            pitches = element.pitches if isinstance(element, music21.chord.Chord) else [element.pitch]
            bucket = raw_onsets.setdefault(offset, {})
            for pitch in pitches:
                previous = bucket.get(pitch.midi)
                value = (duration, velocity)
                if previous is None or value > previous:
                    bucket[pitch.midi] = value

        # AI transcription rarely aligns simultaneous piano keys perfectly.
        # Merge tiny onset jitter into one musical attack before voice tracking.
        grouped: list[tuple[float, dict[int, tuple[float, int]]]] = []
        for offset in sorted(raw_onsets):
            if not grouped or offset - grouped[-1][0] > 0.08:
                grouped.append((offset, dict(raw_onsets[offset])))
                continue
            bucket = grouped[-1][1]
            for midi, value in raw_onsets[offset].items():
                if midi not in bucket or value > bucket[midi]:
                    bucket[midi] = value

        result = []
        for offset, bucket in grouped:
            ordered = sorted(bucket.items(), reverse=True)
            size = len(ordered)
            result.append([
                MelodyCandidate(offset, midi, duration, velocity, rank, size)
                for rank, (midi, (duration, velocity)) in enumerate(ordered)
            ])
        return result

    @staticmethod
    def _emission(candidate: MelodyCandidate) -> float:
        # Melody is usually soprano/top voice, while duration and velocity provide salience.
        topness = 1.0 if candidate.group_size == 1 else 1.0 - candidate.rank / (candidate.group_size - 1)
        return 3.2 * topness + 0.32 * min(candidate.duration, 2.0) + 0.28 * candidate.velocity / 127

    @staticmethod
    def _transition(previous: MelodyCandidate, current: MelodyCandidate) -> float:
        interval = abs(current.midi - previous.midi)
        penalty = interval * 0.075 + max(0, interval - 12) * 0.22
        # A shared inner chord tone should not beat a moving soprano merely because it repeats.
        if current.midi == previous.midi and current.rank > 0:
            penalty += 1.15
        return penalty

    def _track_melody(self, groups: list[list[MelodyCandidate]]) -> list[MelodyCandidate]:
        """Follow a playable upper voice without copying every piano chord tone."""
        if not groups:
            return []

        # When a long soprano note is still sounding, lower accompaniment onsets
        # are not new melody notes.  This also preserves the original duration.
        filtered = []
        active_top_midi = None
        active_top_end = -1.0
        for group in groups:
            onset = group[0].offset
            top = group[0]
            if (
                    active_top_midi is not None
                    and active_top_end > onset + 0.0625
                    and top.midi < active_top_midi - 4
            ):
                continue
            filtered.append(group)
            active_top_midi = top.midi
            active_top_end = onset + top.duration

        # Long silences begin a new phrase. Track each phrase independently so
        # a back-reference can never leak across phrase boundaries.
        phrases: list[list[list[MelodyCandidate]]] = []
        for group in filtered:
            if phrases and group[0].offset - phrases[-1][-1][0].offset > 4.0:
                phrases.append([])
            if not phrases:
                phrases.append([])
            phrases[-1].append(group)
        return [event for phrase in phrases for event in self._track_phrase(phrase)]

    def _track_phrase(self, groups: list[list[MelodyCandidate]]) -> list[MelodyCandidate]:
        scores = [self._emission(c) for c in groups[0]]
        backrefs: list[list[int]] = []
        for index in range(1, len(groups)):
            previous_group, current_group = groups[index - 1], groups[index]
            current_scores, current_backrefs = [], []
            for candidate in current_group:
                options = [
                    score - self._transition(previous, candidate)
                    for score, previous in zip(scores, previous_group)
                ]
                best_index = max(range(len(options)), key=options.__getitem__)
                best_score = options[best_index] + self._emission(candidate)
                current_scores.append(best_score)
                current_backrefs.append(best_index)
            scores = current_scores
            backrefs.append(current_backrefs)

        cursor = max(range(len(scores)), key=scores.__getitem__)
        path = [groups[-1][cursor]]
        for group_index in range(len(groups) - 2, -1, -1):
            cursor = backrefs[group_index][cursor]
            path.append(groups[group_index][cursor])
        path.reverse()
        return path

    def _best_global_shift(self, melody: list[MelodyCandidate]) -> int:
        def score(shift):
            mapped = [event.midi + shift for event in melody]
            in_range = sum(self.MIN_MIDI <= midi <= self.MAX_MIDI for midi in mapped)
            center_cost = sum(abs(midi - 72) for midi in mapped) / max(1, len(mapped))
            return in_range * 100 - center_cost

        shifts = range(-36, 37, 12)
        return max(shifts, key=score)

    def _map_range(self, melody: list[MelodyCandidate], auto_transpose: bool, max_leap: int):
        shift = self._best_global_shift(melody) if auto_transpose else 0
        mapped_events = []
        previous_mapped = previous_raw = None
        for event in melody:
            target = event.midi + shift
            mapped = target
            if not self.MIN_MIDI <= mapped <= self.MAX_MIDI:
                if not auto_transpose:
                    continue
                candidates = [m for m in range(self.MIN_MIDI, self.MAX_MIDI + 1) if m % 12 == event.midi % 12]
                mapped = min(candidates, key=lambda midi: abs(midi - target))
                # More than one octave of local repair means this is not a faithful transfer.
                if abs(mapped - target) > 12:
                    continue
            if previous_mapped is not None:
                if abs(mapped - previous_mapped) > max_leap:
                    continue
                # Never collapse two distinct source notes onto one target pitch.
                if mapped == previous_mapped and event.midi != previous_raw:
                    continue
            mapped_events.append((event, mapped))
            previous_mapped, previous_raw = mapped, event.midi
        return mapped_events

    def adapt(self, score: music21.stream.Score, **kwargs) -> music21.stream.Score:
        auto_transpose = bool(kwargs.get("auto_transpose", True))
        max_leap = int(kwargs.get("max_leap", 12))
        melody = self._track_melody(self._onset_groups(score))
        mapped = self._map_range(melody, auto_transpose, max_leap)

        part = music21.stream.Part()
        part.insert(0, music21.instrument.Violin())
        part.insert(0, music21.clef.TrebleClef())
        for meta in score.flatten().getElementsByClass(
                [music21.meter.TimeSignature, music21.key.KeySignature]
        ):
            part.insert(meta.offset, copy.deepcopy(meta))

        for index, (event, midi) in enumerate(mapped):
            duration = event.duration
            if index + 1 < len(mapped):
                next_offset = mapped[index + 1][0].offset
                duration = min(duration, max(0.125, next_offset - event.offset))
            if duration < 0.125:
                continue
            note = music21.note.Note(midi)
            note.duration.quarterLength = duration
            note.volume.velocity = event.velocity
            part.insert(event.offset, note)

        part = part.quantize(
            quarterLengthDivisors=(4, 3),
            processOffsets=True,
            processDurations=True,
            inPlace=False,
        )
        part.makeRests(fillGaps=True, inPlace=True)
        part.makeMeasures(inPlace=True)
        result = music21.stream.Score()
        result.insert(0, part)
        return result
