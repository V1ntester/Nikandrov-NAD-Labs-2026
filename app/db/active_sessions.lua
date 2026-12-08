-- Pass the cursor from the previous call, or 0 to start.
local cursor = ARGV[1] or "0"
local page = redis.call("SCAN", cursor, "MATCH", "session:*", "COUNT", 100)
-- Encode rows individually so an empty page is represented by [].
local rows = {}
local seen = {}

for _, key in ipairs(page[2]) do
    if not seen[key] then
        seen[key] = true
        local user_id = redis.call("GET", key)
        if user_id then
            local ttl_ms = redis.call("PTTL", key)
            if ttl_ms >= 0 then
                rows[#rows + 1] = cjson.encode({
                    user_id = user_id,
                    ttl_ms = ttl_ms,
                })
            end
        end
    end
end

return '{"cursor":' .. cjson.encode(page[1])
    .. ',"sessions":[' .. table.concat(rows, ",") .. ']}'
