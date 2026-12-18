class_name AudioDirector
extends Node

## Đạo diễn âm thanh: nhạc nền (crossfade + playlist xoay vòng), jingle (ép nhỏ nhạc), ambience nhiều lớp,
## SFX one-shot, tiếng xe Dream của người chơi và emitter 2D cho vật thể di chuyển.
## File WAV sinh bởi tools/audio/generate_audio.py, nằm trong res://game/audio/.
## Nhạc nền: music(track) nhận tên track LOGIC (title, village, memory, battle, final, race); mỗi track là một
## playlist (PLAYLISTS) các bài. Bài của chủ dự án (tools/audio/import_owner_music.py): Về miền Tây, Áo mới Cà Mau,
## Sóc Sờ Bai Sóc Trăng, Bạc Liêu hoài cổ; nhạc đua xe 8-bit (tools/audio/chiptune_race.py). Playlist nhiều bài tự
## crossfade sang bài kế khi bài đang chơi sắp hết; quay lại một track thì chơi tiếp đúng chỗ đã dừng (không phát lại
## từ đầu mỗi lần đổi cảnh). Thiếu hết file của playlist → dùng music_<track>.wav cũ.
## Đè nhạc: bỏ <bài>_custom.ogg/.wav/.mp3 cạnh bài gốc (vd. music_race_custom.ogg) → được ưu tiên.
## Một instance duy nhất (main.gd thêm vào cây); mọi hàm static là no-op an toàn khi chưa có instance.
## Bus "Music", "Ambience", "Sfx" được tạo lúc chạy bằng AudioServer (không sửa project.godot).

const DIR := "res://game/audio/"
const BUS_MUSIC := &"Music"
const BUS_AMB := &"Ambience"
const BUS_SFX := &"Sfx"
const LAYERS: Array[StringName] = [&"birds", &"leaves", &"river", &"crickets", &"crowd", &"village", &"rain"]
const TRACKS: Array[StringName] = [&"village", &"title", &"memory", &"battle", &"final", &"race"]
## Track logic → các bài (tên file không đuôi trong DIR). "village" từ buổi Tối dùng "village_night".
const PLAYLISTS: Dictionary = {
	&"title": ["music_ve_mien_tay"],
	&"village": ["music_ao_moi_ca_mau", "music_soc_so_bai_soc_trang", "music_ve_mien_tay"],
	&"village_night": ["music_bac_lieu_hoai_co", "music_ve_mien_tay"],
	&"memory": ["music_bac_lieu_hoai_co"],
	&"battle": ["music_battle"],
	&"final": ["music_final"],
	&"race": ["music_race"],
}
const MUSIC_EXTS: Array[String] = ["ogg", "wav", "mp3"]
const CUSTOM_SUFFIX := "_custom"
const SONG_XFADE := 3.0 # giây crossfade giữa hai bài trong playlist
const RESUME_TAIL := 8.0 # còn ít hơn chừng này giây thì không chơi tiếp mà sang bài kế
const SFX_POOL := 12
const DUCK_LEVEL := 0.3
const LAYER_RATE := 2.0 # tốc độ mặc định (đơn vị gain/giây) cho ambience_layer gọi mỗi frame
const ENGINE_FADE := 6.0
## Mức mặc định của các bus (dB) — nhạc nằm dưới SFX/ thoại, ambience nằm dưới nhạc.
## set_volumes() nhân thêm (tuyến tính) lên trên các mức này.
const DEFAULT_BUS_DB := {&"Music": -9.0, &"Ambience": -6.0, &"Sfx": -4.0}
const ENGINE_TRIM_DB := -3.0 # xe Dream của người chơi: nhỏ hơn SFX thường một chút
const EMITTER_TRIM_DB := -3.0 # xe máy NPC/ ghe máy (emitter 2D)

static var instance: AudioDirector
static var _cache: Dictionary = {} # tên file → AudioStream (hoặc null nếu thiếu)
static var _variants: Dictionary = {} # tên sfx ngắn → Array[AudioStream]
static var _mult: Array[float] = [1.0, 1.0, 1.0] # hệ số người chơi (music, ambience, sfx)
static var _music_paths: Dictionary = {} # tên bài → đường dẫn res:// thật (đã xét _custom), "" nếu thiếu


## Một kênh có gain được làm mượt trong _process.
class Chan:
	var player: AudioStreamPlayer
	var gain: float = 0.0
	var target: float = 0.0
	var rate: float = 1.0
	var tag: StringName = &""
	var song: String = "" # bài nhạc đang nạp (kênh nhạc)
	var finished: bool = false # bài đã chơi hết (sang bài kế) → không lưu chỗ để chơi tiếp
	var last_pos: float = 0.0

	func _init(p: AudioStreamPlayer) -> void:
		player = p


var _music: Array[Chan] = []
var _music_track: StringName = &""
var _last_track: StringName = &"" # track khác rỗng gần nhất (để trả lại sau màn đua…)
var _resume: Dictionary = {} # tên bài → vị trí (giây) lúc bị tắt giữa chừng
var _last_song: Dictionary = {} # khoá playlist → bài chơi gần nhất
var _jingle: AudioStreamPlayer
var _duck: float = 1.0
var _duck_time: float = 0.0
var _layers: Dictionary = {} # StringName → Chan
var _pool: Array[AudioStreamPlayer] = []
var _pool_next: int = 0
var _engine_idle: Chan
var _engine_run: Chan
var _engine_on: bool = false
var _engine_gain: float = 0.0
var _throttle: float = 0.0
var _throttle_target: float = 0.0
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	name = "AudioDirector"
	_rng.seed = 20240611
	_ensure_buses()
	_apply_bus_volumes()
	for i in range(2):
		_music.append(Chan.new(_new_player("Music%d" % i, BUS_MUSIC)))
	_jingle = _new_player("Jingle", BUS_MUSIC)
	for layer in LAYERS:
		var c := Chan.new(_new_player("Amb_%s" % layer, BUS_AMB))
		c.tag = layer
		_layers[layer] = c
	for i in range(SFX_POOL):
		_pool.append(_new_player("Sfx%d" % i, BUS_SFX))
	_engine_idle = Chan.new(_new_player("EngineIdle", BUS_SFX))
	_engine_run = Chan.new(_new_player("EngineRun", BUS_SFX))


func _enter_tree() -> void:
	instance = self


func _exit_tree() -> void:
	if instance == self:
		instance = null
		# nhả cache để không giữ tài nguyên khi thoát game (emitter đang sống vẫn giữ stream của nó)
		_cache.clear()
		_variants.clear()
		_music_paths.clear()


# ===================================================================== API tĩnh

static func music(track: StringName, fade: float = 1.2) -> void:
	if is_instance_valid(instance):
		instance._play_music(track, fade)


## Track logic đang chơi (&"" = im).
static func current_music() -> StringName:
	return instance._music_track if is_instance_valid(instance) else &""


## Track logic khác rỗng gần nhất (vd. "village" dù vừa tắt nhạc trước màn đua); &"" nếu chưa có.
static func last_music() -> StringName:
	return instance._last_track if is_instance_valid(instance) else &""


static func jingle(jingle_name: StringName) -> void:
	if is_instance_valid(instance):
		instance._play_jingle(jingle_name)


static func ambience(levels: Dictionary, fade: float = 1.5) -> void:
	if is_instance_valid(instance):
		instance._set_ambience(levels, fade)


static func ambience_layer(layer: StringName, level: float) -> void:
	if is_instance_valid(instance):
		instance._set_layer(layer, level, LAYER_RATE)


static func sfx(sfx_name: StringName, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	if is_instance_valid(instance):
		instance._play_sfx(sfx_name, volume_db, pitch)


## Cao độ tiếng máy xe người chơi (×): xe độ móc pô / pô lửa hú cao hơn (player.gd đặt).
static var engine_pitch: float = 1.0


static func engine(active: bool, throttle: float = 0.0) -> void:
	if is_instance_valid(instance):
		instance._engine_on = active
		instance._throttle_target = clampf(throttle, 0.0, 1.0)


static func make_emitter(sound: StringName, max_distance: float = 300.0, volume_db: float = 0.0) -> AudioStreamPlayer2D:
	var player := AudioStreamPlayer2D.new()
	player.name = "Emitter_" + String(sound)
	var stream: AudioStream = null
	for file in ["loop_" + String(sound), String(sound), "amb_" + String(sound)]:
		stream = _load(file, true)
		if stream != null:
			break
	if stream == null:
		return player # dummy im lặng: không stream, không autoplay
	player.stream = stream
	player.max_distance = max_distance
	player.attenuation = 1.6
	player.volume_db = volume_db + EMITTER_TRIM_DB
	player.bus = _bus_or_master(BUS_SFX)
	player.autoplay = true
	# lệch pha ngẫu nhiên để nhiều emitter cùng loại không đồng pha
	var length := stream.get_length()
	player.ready.connect(func() -> void:
		if player.is_inside_tree() and length > 0.0:
			player.play(randf() * length), CONNECT_ONE_SHOT)
	return player


static func set_volumes(music_linear: float, ambience_linear: float, sfx_linear: float) -> void:
	_mult = [clampf(music_linear, 0.0, 1.0), clampf(ambience_linear, 0.0, 1.0), clampf(sfx_linear, 0.0, 1.0)]
	_apply_bus_volumes()


## Mức bus = mặc định (DEFAULT_BUS_DB) + hệ số người chơi; hệ số 0 → tắt tiếng bus.
static func _apply_bus_volumes() -> void:
	var buses: Array[StringName] = [BUS_MUSIC, BUS_AMB, BUS_SFX]
	for i in range(3):
		var idx := AudioServer.get_bus_index(buses[i])
		if idx >= 0:
			AudioServer.set_bus_volume_db(idx, float(DEFAULT_BUS_DB[buses[i]]) + linear_to_db(maxf(_mult[i], 0.0001)))
			AudioServer.set_bus_mute(idx, _mult[i] <= 0.0001)


# ===================================================================== nạp stream

static func _load(file: String, loop: bool) -> AudioStream:
	if _cache.has(file):
		return _cache[file]
	var path := DIR + file + ".wav"
	var stream: AudioStream = null
	if ResourceLoader.exists(path):
		stream = load(path) as AudioStream
	if stream != null and loop:
		_ensure_loop(stream)
	_cache[file] = stream
	return stream


## Đường dẫn thật của một bài: <bài>_custom.(ogg|wav|mp3) nếu có, rồi <bài>.(wav|ogg|mp3); "" nếu thiếu.
static func _music_path(song: String) -> String:
	if _music_paths.has(song):
		return _music_paths[song]
	var found := ""
	for path in [song + CUSTOM_SUFFIX + ".ogg", song + CUSTOM_SUFFIX + ".wav", song + CUSTOM_SUFFIX + ".mp3",
			song + ".wav", song + ".ogg", song + ".mp3"]:
		if ResourceLoader.exists(DIR + path):
			found = DIR + path
			break
	_music_paths[song] = found
	return found


static func _music_stream(song: String) -> AudioStream:
	var path := _music_path(song)
	if path == "":
		return null
	if _cache.has(path):
		return _cache[path]
	var stream := load(path) as AudioStream
	if stream != null:
		_ensure_loop(stream)
	_cache[path] = stream
	return stream


## Bật loop (WAV: forward 0 → hết file nếu import chưa bật – file có chunk smpl nên thường đã bật sẵn).
static func _ensure_loop(stream: AudioStream) -> void:
	if stream is AudioStreamOggVorbis:
		(stream as AudioStreamOggVorbis).loop = true
		return
	if stream is AudioStreamMP3:
		(stream as AudioStreamMP3).loop = true
		return
	var wav := stream as AudioStreamWAV
	if wav == null or wav.loop_mode == AudioStreamWAV.LOOP_FORWARD:
		return
	var frames := int(round(wav.get_length() * float(wav.mix_rate)))
	wav.loop_begin = 0
	wav.loop_end = frames
	wav.loop_mode = AudioStreamWAV.LOOP_FORWARD


static func _sfx_streams(sfx_name: StringName) -> Array:
	if _variants.has(sfx_name):
		return _variants[sfx_name]
	var list: Array = []
	var base := "sfx_" + String(sfx_name)
	var single := _load(base, false)
	if single != null:
		list.append(single)
	else:
		for i in range(1, 9):
			var v := _load("%s_%d" % [base, i], false)
			if v == null:
				break
			list.append(v)
	_variants[sfx_name] = list
	return list


static func _bus_or_master(bus: StringName) -> StringName:
	return bus if AudioServer.get_bus_index(bus) >= 0 else &"Master"


static func _ensure_buses() -> void:
	for bus in [BUS_MUSIC, BUS_AMB, BUS_SFX]:
		if AudioServer.get_bus_index(bus) >= 0:
			continue
		AudioServer.add_bus()
		var idx := AudioServer.bus_count - 1
		AudioServer.set_bus_name(idx, bus)
		AudioServer.set_bus_send(idx, &"Master")


func _new_player(player_name: String, bus: StringName) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.name = player_name
	p.bus = _bus_or_master(bus)
	p.volume_db = -80.0
	add_child(p)
	return p


# ===================================================================== hiện thực

func _play_music(track: StringName, fade: float) -> void:
	if track == _music_track:
		return
	var rate := 1.0 / maxf(fade, 0.01)
	_music_track = track
	if track == &"":
		for c in _music:
			c.target = 0.0
			c.rate = rate
		return
	_last_track = track
	_switch_song(_pick_song(track), rate, true)


## Khoá playlist của track (village về tối → village_night).
func _playlist_key(track: StringName) -> StringName:
	if track == &"village" and _is_night():
		return &"village_night"
	return track


static func _is_night() -> bool:
	return GameState.period() >= GameState.Period.TOI


## Các bài có file của track; không có bài nào → music_<track> (bộ nhạc cũ).
func _playlist(track: StringName) -> Array[String]:
	var out: Array[String] = []
	for song in PLAYLISTS.get(_playlist_key(track), []):
		if _music_path(String(song)) != "":
			out.append(String(song))
	if out.is_empty() and track != &"":
		out.append("music_" + String(track))
	return out


## Bài để bắt đầu track: bài lần trước nếu còn dở (chơi tiếp), không thì bài kế trong vòng.
func _pick_song(track: StringName) -> String:
	var list := _playlist(track)
	var last: String = String(_last_song.get(_playlist_key(track), ""))
	if last == "" or not list.has(last):
		return list[0]
	for c in _music:
		if c.song == last and c.player.playing:
			return last # còn đang vang (vừa fade out) → kéo lên lại
	if _resume.has(last):
		var stream := _music_stream(last)
		if stream != null and float(_resume[last]) < stream.get_length() - RESUME_TAIL:
			return last
	return list[(list.find(last) + 1) % list.size()]


## Crossfade sang bài song (gắn tag = track hiện tại). resume: chơi tiếp chỗ đã dừng nếu có.
func _switch_song(song: String, rate: float, resume: bool) -> void:
	_last_song[_playlist_key(_music_track)] = song
	# kênh đang chơi đúng bài này (vừa bị fade out, hoặc track khác dùng chung bài) → kéo lên lại, không phát từ đầu
	for c in _music:
		if c.song == song and c.player.playing:
			c.target = 1.0
			c.rate = rate
			c.tag = _music_track
			c.finished = false
			for other in _music:
				if other != c:
					other.target = 0.0
					other.rate = rate
			return
	for c in _music:
		c.target = 0.0
		c.rate = rate
	var stream := _music_stream(song)
	if stream == null:
		return
	# chọn kênh nhỏ hơn để thay bài mới
	var free: Chan = _music[0] if _music[0].gain <= _music[1].gain else _music[1]
	_remember(free)
	free.player.stop()
	free.player.stream = stream
	free.tag = _music_track
	free.song = song
	free.finished = false
	free.gain = 0.0
	free.target = 1.0
	free.rate = rate
	free.player.volume_db = -80.0
	var from := 0.0
	if resume and _resume.has(song):
		from = float(_resume[song])
		if from >= stream.get_length() - RESUME_TAIL:
			from = 0.0
	_resume.erase(song)
	free.last_pos = from
	free.player.play(from)


## Lưu chỗ đang chơi của kênh (trước khi dừng) để lần sau chơi tiếp.
func _remember(c: Chan) -> void:
	if c.song == "" or not c.player.playing:
		return
	if c.finished:
		_resume.erase(c.song)
	else:
		_resume[c.song] = c.player.get_playback_position()


## Bài đang chơi sắp hết (hoặc vừa quay vòng) → crossfade sang bài kế trong playlist;
## đổi playlist (ngày ↔ đêm) cũng chờ hết bài đang chơi mới đổi.
func _update_playlist() -> void:
	if _music_track == &"":
		return
	var active: Chan = null
	for c in _music:
		if c.tag == _music_track and c.target > 0.0 and c.player.playing:
			active = c
	if active == null or active.player.stream == null:
		return
	var length := active.player.stream.get_length()
	var pos := active.player.get_playback_position()
	var wrapped := pos + 1.0 < active.last_pos
	active.last_pos = pos
	if length <= SONG_XFADE * 2.0 or (pos < length - SONG_XFADE and not wrapped):
		return
	var list := _playlist(_music_track)
	if list.size() <= 1 and list.has(active.song):
		return # một bài: tự loop
	var idx := list.find(active.song)
	var next: String = list[(idx + 1) % list.size()] if idx >= 0 else list[0]
	if next == active.song:
		return
	active.finished = true
	_resume.erase(next)
	_switch_song(next, 1.0 / SONG_XFADE, false)


func _play_jingle(jingle_name: StringName) -> void:
	var stream := _load("jingle_" + String(jingle_name), false)
	if stream == null:
		return
	_jingle.stream = stream
	_jingle.volume_db = 0.0
	_jingle.play()
	_duck_time = maxf(stream.get_length() - 0.4, 0.3)


func _set_ambience(levels: Dictionary, fade: float) -> void:
	var rate := 1.0 / maxf(fade, 0.01)
	for layer in LAYERS:
		_set_layer(layer, float(levels.get(layer, 0.0)), rate)


func _set_layer(layer: StringName, level: float, rate: float) -> void:
	var c: Chan = _layers.get(layer)
	if c == null:
		return
	c.target = clampf(level, 0.0, 1.0)
	c.rate = rate
	if c.target > 0.0 and not c.player.playing:
		var stream := _load("amb_" + String(layer), true)
		if stream == null:
			return
		c.player.stream = stream
		c.gain = 0.0
		c.player.volume_db = -80.0
		c.player.play(_rng.randf() * stream.get_length())


func _play_sfx(sfx_name: StringName, volume_db: float, pitch: float) -> void:
	var streams := _sfx_streams(sfx_name)
	if streams.is_empty():
		return
	var player: AudioStreamPlayer = null
	for i in range(SFX_POOL):
		var p: AudioStreamPlayer = _pool[(_pool_next + i) % SFX_POOL]
		if not p.playing:
			player = p
			break
	if player == null:
		player = _pool[_pool_next]
	_pool_next = (_pool_next + 1) % SFX_POOL
	player.stream = streams[_rng.randi_range(0, streams.size() - 1)]
	player.volume_db = volume_db
	player.pitch_scale = clampf(pitch, 0.05, 8.0)
	player.play()


func _process(delta: float) -> void:
	# ép nhỏ nhạc khi có jingle
	_duck_time = maxf(_duck_time - delta, 0.0)
	var duck_target := DUCK_LEVEL if _duck_time > 0.0 else 1.0
	_duck = move_toward(_duck, duck_target, delta * (5.0 if duck_target < _duck else 0.8))
	_update_playlist()
	for c in _music:
		_step(c, delta, _duck)
	for layer in LAYERS:
		_step(_layers[layer], delta, 1.0)
	_process_engine(delta)


func _step(c: Chan, delta: float, mul: float) -> void:
	if not c.player.playing:
		return
	c.gain = move_toward(c.gain, c.target, c.rate * delta)
	c.player.volume_db = linear_to_db(maxf(c.gain * mul, 0.0001))
	if c.target <= 0.0 and c.gain <= 0.0:
		_remember(c)
		c.player.stop()
		c.tag = &""
		c.song = ""


func _process_engine(delta: float) -> void:
	var up := _throttle_target > _throttle
	_throttle = move_toward(_throttle, _throttle_target, delta * (2.5 if up else 1.5))
	_engine_gain = move_toward(_engine_gain, 1.0 if _engine_on else 0.0, delta * ENGINE_FADE)
	if _engine_gain <= 0.0:
		for c in [_engine_idle, _engine_run]:
			if c.player.playing:
				c.player.stop()
		return
	for pair in [[_engine_idle, "loop_bike_idle"], [_engine_run, "loop_bike_run"]]:
		var c: Chan = pair[0]
		if not c.player.playing:
			var stream := _load(pair[1], true)
			if stream == null:
				continue
			c.player.stream = stream
			c.player.play(_rng.randf() * stream.get_length())
	# idle → chạy: crossfade công suất đều, cao độ tăng mượt theo ga
	var x := clampf((_throttle - 0.08) / 0.32, 0.0, 1.0)
	var idle_gain := cos(x * PI * 0.5) * _engine_gain
	var run_gain := sin(x * PI * 0.5) * _engine_gain
	_engine_idle.gain = idle_gain
	_engine_run.gain = run_gain
	_engine_idle.player.volume_db = linear_to_db(maxf(idle_gain, 0.0001)) + ENGINE_TRIM_DB
	_engine_run.player.volume_db = linear_to_db(maxf(run_gain, 0.0001)) + ENGINE_TRIM_DB
	_engine_idle.player.pitch_scale = (1.0 + 1.5 * minf(_throttle, 0.4)) * engine_pitch
	_engine_run.player.pitch_scale = (0.75 + 0.4 * _throttle) * engine_pitch
