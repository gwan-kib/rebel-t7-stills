/* qemu-eos contributors, hw/eos/mpu.c at 4b667a1d3c08ab7a55835d15ddbd884fa754946d. GPL v2. */
int prev_value = eos_state->mpu.status;
        eos_state->mpu.status = value;

        if (value & eos_state->model->mpu_request_bitmask)
        {
            if (eos_state->mpu.receiving)
            {
                if (eos_state->mpu.recv_index && eos_state->mpu.recv_index == eos_state->mpu.recv_buffer[0])
                {
                    msg = "Receive finished";
                    eos_state->mpu.receiving = 0;
                    receive_finished = 1;
                }
                else
                {
                    msg = "Unknown request while receiving";
                }
            }
            else if (eos_state->mpu.sending)
            {
                msg = "Unknown request while sending";
            }
            else /* idle */
            {
                if (value == 0x46)
                {
                    msg = "init";
                }
            }
        }
        else if (prev_value & eos_state->model->mpu_request_bitmask)
        {
            /* receive request: transition of bit (1<<1) from high to low */
            msg = "Receive request %s";
            msg_arg1 = (intptr_t) "";

            if (eos_state->mpu.receiving)
            {
                msg_arg1 = (intptr_t) "(I'm busy receiving stuff!)";
            }
            else if (eos_state->mpu.sending)
            {
                msg_arg1 = (intptr_t) "(I'm busy sending stuff, but I'll try!)";
                eos_state->mpu.receiving = 1;
                eos_state->mpu.recv_index = 0;
            }
            else
            {
                eos_state->mpu.receiving = 1;
                eos_state->mpu.recv_index = 0;
                eos_trigger_int(eos_state->model->mpu_mreq_interrupt, 0);   /* MREQ */
                /* next steps in eos_handle_mreq -> mpu_handle_mreq_interrupt */
            }
        }
