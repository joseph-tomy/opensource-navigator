require_relative 'auth_service'
require_relative 'logger'
require_relative 'user'

def run_demo
  user = User.new('Ada', 'ada@example.com')
  service = AuthService.new(user)
  AppLogger.info("result=#{service.login} payload=#{user.to_json_payload}")
end
