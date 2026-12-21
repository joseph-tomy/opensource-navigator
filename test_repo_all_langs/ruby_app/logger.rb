module AppLogger
  def self.info(message)
    puts "[INFO] #{message}"
  end

  def self.error(message)
    warn "[ERROR] #{message}"
  end
end
