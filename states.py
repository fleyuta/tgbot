user_state = {}
user_data = {}

def reset(uid):
    user_state.pop(uid, None)
    user_data.pop(uid, None)

def in_state(name):
    return lambda m: user_state.get(m.from_user.id) == name