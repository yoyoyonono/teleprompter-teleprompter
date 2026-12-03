package appcode.ui.title;

import com.rsc_games.velocity.audio.AudioClip;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;
import com.rsc_games.velocity.sprite.ui.UIButton;
import com.rsc_games.velocity.util.Transform;

public class QuitButton extends UIButton {
    AudioClip select;
    AudioClip hover;

    public QuitButton(AnchorPoint anchor, Transform transform, String image, String hoverImage) {
        super(anchor, transform, "quit btn", image, hoverImage);
        this.transform.setZOrder(10);
        this.select = new AudioClip("./resources/title/menu-select-nonfinal.wav", false);
        this.hover = new AudioClip("./resources/title/menu-hover.wav", false);
    }

    @Override
    public void clicked() {
        // TODO: system.exit
        this.select.play();
        System.exit(0);
    }

    @Override
    public void onHover() {
        this.hover.play();
    }

    @Override
    public void onMouseLeave() {
        
    }
    
}
