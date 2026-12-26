# The speech models, from the cache of this repository, or (once) from Hugging Face, which answers "too many requests" at busy times.
#   bash voices/models.sh /tmp/v/bin
for wait in 10 25 45 0; do
  if "$1/hf" download Qwen/Qwen3-TTS-12Hz-1.7B-Base --quiet > /dev/null && "$1/hf" download Systran/faster-whisper-small.en --quiet > /dev/null; then exit 0; fi
  [ "$wait" = 0 ] || sleep $((wait + RANDOM % 15))
done
exit 1
